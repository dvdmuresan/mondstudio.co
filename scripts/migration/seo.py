"""SEO enrichment layer, applied by build_v2.py to every generated page.

Sources of truth: titles, descriptions and project facts = the page being built (approved v2 copy,
or production copy for the adapted pages); entity facts, attribution and share images = seo.json.
Nothing here edits visible copy. Output is deterministic.
"""
import hashlib, html, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGIN = 'https://www.mondstudio.co'
CFG = json.loads((HERE / 'seo.json').read_text())
PUB = json.loads((HERE / 'publication.json').read_text())
STUDIO_ID = ORIGIN + '/#organization'
SITE_ID = ORIGIN + '/#website'
SIZE = (1200, 630)

def url_of(slug):
    return f'{ORIGIN}/{slug + "/" if slug else ""}'

def text(fragment):
    fragment = re.sub(r'<br[^>]*>', ' ', fragment)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', fragment))).strip()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

# ---------------------------------------------------------------- share images

def share_images(root, pages):
    """1200x630 JPEG crops of existing approved assets. Regenerated only when a source changes."""
    record_path = HERE / 'share-images.json'
    old = json.loads(record_path.read_text()) if record_path.exists() else {}
    record = {}
    for source in sorted(set(CFG['share_images'].values())):
        src = root / source
        name = re.sub(r'[^a-z0-9]+', '-', Path(source).stem.lower()).strip('-')
        out = f'assets/site/social/{name}.jpg'
        entry = old.get(source)
        if not (entry and entry['file'] == out and entry['source_sha256'] == sha(src)
                and (root / out).is_file() and entry['sha256'] == sha(root / out)):
            from PIL import Image, ImageOps
            (root / out).parent.mkdir(parents=True, exist_ok=True)
            image = Image.open(src).convert('RGB')
            upscaled = image.width < SIZE[0] or image.height < SIZE[1]
            ImageOps.fit(image, SIZE, Image.LANCZOS).save(root / out, 'JPEG', quality=86, optimize=True, progressive=True)
            entry = {'file': out, 'source': source, 'source_size': list(image.size), 'upscaled': upscaled,
                     'source_sha256': sha(src), 'sha256': sha(root / out), 'bytes': (root / out).stat().st_size}
        alt = CFG['share_alt'].get(source)
        for page in ([] if alt else pages.values()):
            for tag in re.findall(r'<(?:img|video)\b[^>]*>', page):
                if Path(source).name in tag:
                    found = re.search(r'\s(?:alt|aria-label)="([^"]+)"', tag)
                    if found:
                        alt = html.unescape(found[1])
                        break
            if alt:
                break
        assert alt, f'no alt text for share image {source}'
        entry['alt'] = alt
        entry['alt_origin'] = 'new factual alt (seo.json), owner review' if source in CFG['share_alt'] else 'existing page markup'
        record[source] = entry
    record_path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
    return record

# ---------------------------------------------------------------- facts read from pages

def title_of(page):
    return text(re.search(r'<title>(.*?)</title>', page, re.S)[1])

def description_of(page):
    return html.unescape(re.search(r'<meta name="description" content="([^"]*)"', page)[1])

def facts_of(page):
    aside = page[page.index('<aside'):page.index('</aside>')]
    return {text(k).rstrip(':'): text(v) for k, v in re.findall(r'<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>', aside, re.S)}

def service_entries(page):
    entries = []
    for anchor, body in re.findall(r'<section class="svc" id="([\w-]+)"[^>]*>(.*?)</section>', page, re.S):
        entries.append({'anchor': anchor,
                        'name': text(re.search(r'<h2[^>]*>(.*?)</h2>', body, re.S)[1]),
                        'description': text(re.search(r'<h3 class="svc__lead">(.*?)</h3>', body, re.S)[1]),
                        'projects': [s for s in re.findall(r'href="/([\w-]+)/"', body) if s in CFG['projects']]})
    names = [e['name'] for e in entries]
    assert names == CFG['services'], f'services page does not match the seven approved categories: {names}'
    return entries

def service_id(entry):
    return f'{ORIGIN}/services/#{entry["anchor"]}-service'

# ---------------------------------------------------------------- JSON-LD

def ref(node_id):
    return {'@id': node_id}

def person(name):
    node = {'@type': 'Person', 'name': name}
    if name == CFG['studio']['founder']:
        node['@id'] = ORIGIN + '/about/#david-muresan'
    return node

def studio_stub():
    return {'@type': 'ProfessionalService', '@id': STUDIO_ID, 'name': CFG['studio']['name'], 'url': ORIGIN + '/'}

def website():
    return {'@type': 'WebSite', '@id': SITE_ID, 'url': ORIGIN + '/', 'name': CFG['studio']['name'],
            'alternateName': CFG['studio']['alternateName'], 'publisher': ref(STUDIO_ID), 'inLanguage': 'en'}

def studio_full(home, services, image):
    s = CFG['studio']
    node = studio_stub()
    node.update({'alternateName': s['alternateName'], 'legalName': s['legalName'], 'description': description_of(home),
                 'logo': ORIGIN + s['logo'], 'image': image, 'email': s['email'], 'telephone': s['telephone'],
                 'founder': person(s['founder']), 'address': {'@type': 'PostalAddress', **s['address']},
                 'areaServed': [{'@type': 'City', 'name': c} for c in s['areaServed']], 'sameAs': s['sameAs'],
                 'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Services', 'itemListElement': [
                     {'@type': 'Offer', 'itemOffered': {'@type': 'Service', '@id': service_id(e), 'name': e['name']}} for e in services]}})
    return node

def project(slug, page, image):
    meta, facts, url = CFG['projects'][slug], facts_of(page), url_of(slug)
    heading = text(re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)[1])
    node = {'@type': 'CreativeWork', '@id': url + '#project', 'url': url,
            'name': facts['Project'] if slug == 'friss-kakas' else heading,
            'description': description_of(page), 'image': image,
            'creator': ref(STUDIO_ID) if meta['creator'] == 'studio' else person(meta['creator']),
            'mainEntityOfPage': url, 'isPartOf': ref(SITE_ID), 'inLanguage': 'en'}
    if meta.get('contributor'):
        node['contributor'] = [person(n) for n in meta['contributor']]
    if meta.get('producer'):
        node['producer'] = [{'@type': t, 'name': n} for t, n in meta['producer']]
    if meta.get('client'):
        node['about'] = {'@type': 'Organization', 'name': meta['client']}
    if meta.get('awards'):
        node['award'] = meta['awards']
    node['dateCreated'] = facts['Year']
    node['genre'] = facts.get('Project Type') or facts['Tag']
    if facts.get('Services'):
        node['keywords'] = [v.strip() for v in facts['Services'].split(',')]
    if facts.get('Location'):
        node['locationCreated'] = {'@type': 'Place', 'name': facts['Location']}
    return node

def graph(slug, pages, image):
    page, url = pages[slug], url_of(slug)
    nodes = [studio_full(page, service_entries(pages['services']), image) if slug == '' else studio_stub(), website()]
    if slug in CFG['projects']:
        return nodes + [project(slug, page, image)]
    webpage = {'@type': CFG['page_types'][slug], '@id': url + '#webpage', 'url': url, 'name': title_of(page),
               'description': description_of(page), 'isPartOf': ref(SITE_ID), 'inLanguage': 'en',
               'primaryImageOfPage': {'@type': 'ImageObject', 'url': image, 'width': SIZE[0], 'height': SIZE[1]}}
    extra = []
    if slug == '':
        webpage['about'] = ref(STUDIO_ID)
    elif slug == 'about':
        webpage['mainEntity'] = ref(STUDIO_ID)
        for name in CFG['collaborators']:
            assert name in text(page), f'collaborator not visible on About: {name}'
        webpage['mentions'] = [person(n) for n in CFG['collaborators']]
    elif slug == 'services':
        entries = service_entries(page)
        webpage['mainEntity'] = {'@type': 'ItemList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'item': ref(service_id(e))} for i, e in enumerate(entries)]}
        extra = [{'@type': 'Service', '@id': service_id(e), 'name': e['name'], 'serviceType': e['name'],
                  'description': e['description'], 'url': url + '#' + e['anchor'], 'provider': ref(STUDIO_ID)} for e in entries]
    elif slug == 'work':
        grid = re.search(r'id="work-grid">(.*?)<div class="work-list"', page, re.S)[1]
        listed = [s for s in re.findall(r'<a class="work-card" href="/([\w-]+)/"', grid) if s in PUB['published']]
        assert listed, 'work: no static project links'
        webpage['mainEntity'] = {'@type': 'ItemList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'url': url_of(s)} for i, s in enumerate(listed)]}
    elif slug == 'visual-identity-art-direction':
        sid = url + '#service'
        webpage['mainEntity'] = ref(sid)
        extra = [{'@type': 'Service', '@id': sid, 'name': 'Visual Identity & Art Direction',
                  'serviceType': ['Visual Identity', 'Art Direction'], 'description': description_of(page),
                  'url': url, 'provider': ref(STUDIO_ID)}]
    return nodes + [webpage] + extra

# ---------------------------------------------------------------- head and markup

def head_tags(slug, page, entry):
    def existing(prop, fallback):
        found = re.search(rf'<meta property="{prop}" content="([^"]*)"', page)
        return html.unescape(found[1]) if found else fallback
    title = existing('og:title', title_of(page))
    desc = existing('og:description', description_of(page))
    image = f'{ORIGIN}/{entry["file"]}'
    og = [('og:type', 'article' if slug in CFG['projects'] else 'website'), ('og:site_name', CFG['site_name']),
          ('og:title', title), ('og:description', desc), ('og:url', url_of(slug)), ('og:image', image),
          ('og:image:type', 'image/jpeg'), ('og:image:width', str(SIZE[0])), ('og:image:height', str(SIZE[1])),
          ('og:image:alt', entry['alt'])]
    twitter = [('twitter:card', 'summary_large_image'), ('twitter:title', title), ('twitter:description', desc),
               ('twitter:image', image), ('twitter:image:alt', entry['alt'])]
    lines = [f'<meta property="{k}" content="{html.escape(v)}" />' for k, v in og]
    lines += [f'<meta name="{k}" content="{html.escape(v)}" />' for k, v in twitter]
    return lines, image

def semantics(slug, page):
    """Nonvisual markup corrections. The class carries the styling, so rendering is meant to be unchanged."""
    if slug == '':
        page, count = re.subn(r'<h3 class="feature__title"([^>]*)>(.*?)</h3>', r'<h2 class="feature__title"\1>\2</h2>', page, flags=re.S)
        assert count in (0, 3) and page.count('<h2 class="feature__title"') == 3, 'home feature headings changed'
    return page

def enrich_all(root, pages):
    """pages: {slug: html}. Returns the enriched copy."""
    images = share_images(root, pages)
    pages = {slug: semantics(slug, page) for slug, page in pages.items()}
    result = {}
    for slug, page in pages.items():
        published = slug in PUB['published']
        source = CFG['share_images'][slug if published else 'default']
        lines, image = head_tags(slug, page, images[source])
        page = re.sub(r'\n?[ \t]*<meta (?:property="og:[\w:]+"|name="twitter:[\w:]+")[^>]*>', '', page)
        page = re.sub(r'\n?[ \t]*<script type="application/ld\+json">.*?</script>', '', page, flags=re.S)
        if published:
            data = json.dumps({'@context': 'https://schema.org', '@graph': graph(slug, pages, image)},
                              ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
            lines.append(f'<script type="application/ld+json">{data}</script>')
        block = ''.join('\n  ' + line for line in lines)
        page, count = re.subn(r'<link rel="canonical"[^>]*>', lambda m: m[0] + block, page, count=1)
        assert count == 1, f'{slug}: no canonical'
        result[slug] = page
    return result
