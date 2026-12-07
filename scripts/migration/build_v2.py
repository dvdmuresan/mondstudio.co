#!/usr/bin/env python3
"""Assemble the deployment root (repository root) from the approved v2 sources.

Usage: python3 scripts/migration/build_v2.py [source-folder]
The source folder defaults to <repo>/_source (v2/ design source, plus the start-a-project
scripts). Files that older builds took from outside v2/ are resolved through
dependency-map.json, so no other local folder is needed. Output pages are always
development (noindex); the full production sequence is scripts/build-site.py.
Never writes to the source folder.
"""
import hashlib, html, json, os, re, shutil, subprocess, sys
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OLD = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / '_source'
SRC = OLD / 'v2'
ORIGIN = 'https://www.mondstudio.co'
PUB = json.loads((HERE / 'publication.json').read_text())
OUT = ROOT / 'assets/site'
ASSET_ATTRS = {'data-thumb', 'href', 'src', 'poster', 'data-src', 'data-img', 'data-href', 'data-peek', 'data-full', 'data-lightbox-src'}
SKIP = ('#', 'data:', 'blob:', 'mailto:', 'tel:', 'javascript:', '//')

def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()

DEPS = {}
DEPMAP = json.loads((HERE / 'dependency-map.json').read_text())  # inputs that are not kept in _source/

def available(path):
    """A real source file, or an input recorded in dependency-map.json."""
    return path.is_file() or (OLD in path.parents and path.relative_to(OLD).as_posix() in DEPMAP)

def dependency(path, owner):
    """Public URL of a file that older builds took from outside the design source. Every such input is recorded in
    dependency-map.json (strategy + destination); the build neither reads Git history nor guesses."""
    rel = path.relative_to(OLD).as_posix()
    if rel not in DEPS:
        if rel not in DEPMAP:
            raise SystemExit('Input not recorded in scripts/migration/dependency-map.json: ' + rel)
        entry = DEPMAP[rel]
        DEPS[rel] = (entry['strategy'], entry['destination'])
        if entry['strategy'] != 'sanity-original':
            target = ROOT / unquote(entry['destination']).lstrip('/')
            if entry['strategy'] == 'copy' and path.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
                if rel == 'start-a-project/inquiry.js':
                    dependency(OLD / 'start-a-project/submission.js', 'inquiry.js')
            assert target.is_file(), 'missing static input: ' + rel + ' -> ' + entry['destination']
    return DEPS[rel][1]

def resolve(value, source, link=False):
    """Map a reference found in a v2 file to its deployment URL; None when it is not a local file."""
    value = value.strip()
    if not value or value.startswith(SKIP) or '${' in value:
        return None
    url = urlsplit(value)
    suffix = ('?' + url.query if url.query else '') + ('#' + url.fragment if url.fragment else '')
    if url.scheme:
        if url.netloc != 'www.mondstudio.co':
            return None
        if link and url.path.strip('/') in PUB['published'] + PUB['unpublished']:
            return url.path + suffix
        return None
    if not url.path:
        return None
    base = SRC if url.path.startswith('/') else source.parent
    path = Path(os.path.normpath(base / unquote(url.path).lstrip('/')))
    if path.is_dir() or path.name == 'index.html':
        folder = path.parent if path.name == 'index.html' else path
        if folder == SRC:
            return '/' + suffix
        if SRC in folder.parents:
            return '/' + folder.relative_to(SRC).as_posix() + '/' + suffix
        return None
    if not available(path):
        return None
    if SRC in path.parents:
        rel = path.relative_to(SRC).as_posix()
        return '/assets/site/' + quote(rel[7:] if rel.startswith('assets/') else rel) + suffix
    target = dependency(path, source.name)
    return target if target.startswith('https://') else target + suffix

def rewrite_html(source):
    page = source.read_text()
    def attr(match):
        name, value = match[1], html.unescape(match[2])
        if name in ('srcset', 'imagesrcset'):
            items = []
            for item in value.split(','):
                parts = item.split()
                if parts:
                    parts[0] = resolve(parts[0], source) or parts[0]
                    items.append(' '.join(parts))
            new = ', '.join(items)
        elif name in ASSET_ATTRS or value.startswith(('../', './', 'assets/')):
            new = resolve(value, source, link=name == 'href')
        else:
            return match[0]
        if new is None or new == value:
            return match[0]
        return f'{name}="{html.escape(new, quote=True)}"'
    def tag(match):
        whole = match[0]
        if 'rel="canonical"' in whole:
            return whole
        return re.sub(r'(?<![\w-])([a-zA-Z][\w-]*)="([^"]*)"', attr, whole)
    page = re.sub(r'<[a-zA-Z](?:"[^"]*"|\'[^\']*\'|[^\'">])*>', tag, page)
    page = page.replace('data-root="/"', 'data-root="/"').replace('data-root="../"', 'data-root="/"')
    def social(match):
        path = OLD / unquote(match[2]).lstrip('/')
        if not available(path):
            return match[0]
        url = dependency(path, source.name)
        return match[1] + (url if url.startswith('https://') else ORIGIN + url) + '"'
    page = re.sub(r'(<meta (?:property="og:image"|name="twitter:image") content=")' + re.escape(ORIGIN) + r'/([^"]+)"', social, page)
    return page

def replace_once(text, old, new, label):
    assert text.count(old) >= 1, f'{label}: expected text not found: {old[:60]}'
    return text.replace(old, new, 1)

def build_scripts():
    OUT.mkdir(parents=True, exist_ok=True)
    for path in sorted(SRC.rglob('*')):
        rel = path.relative_to(SRC)
        if not path.is_file() or rel.parts[0].startswith('archive') or path.name.startswith('.') or path.suffix == '.html':
            continue
        target = OUT / (Path(*rel.parts[1:]) if rel.parts[0] == 'assets' else rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == '.css':
            css = re.sub(r'url\(\s*(["\']?)((?!data:)[^)"\']+)\1\s*\)',
                         lambda m: f'url("{resolve(m[2], path) or m[2]}")', path.read_text())
            target.write_text(css)
        else:
            shutil.copyfile(path, target)
    contact = OUT / 'v2-contact.js'
    contact.write_text(replace_once(contact.read_text(), "new URL('start-a-project/', document.currentScript.src).pathname", "window.MONDLocale?.url('/start-a-project/') || '/start-a-project/'", 'contact'))
    pages = OUT / 'v2-pages.js'
    js = pages.read_text()
    js = replace_once(js, "document.body.dataset.root || '../'; // path from this page to v2/", "document.body.dataset.root || '/'; // deployment root", 'root')
    js = replace_once(js, "const up = '../../'; // from v2/work/ to the site root (media lives there)", "const up = ''; // media URLs below are absolute", 'up')
    start, end = js.index('const MEDIA = {'), js.index('// Same order as the live Work page')
    block = re.sub(r"(video|poster|img): '([^']+)'", lambda m: f"{m[1]}: '{dependency(OLD / m[2], 'v2-pages.js')}'", js[start:end])
    block = block.replace('const MEDIA = {', "const MEDIA = {\n      megamontaj: { video: 'https://cdn.sanity.io/files/sij01e0v/production/8b8fd787f1d95405902c03e023ded9c06d171b12.mp4', poster: '/assets/images/posters/megamontaj/brand-motion.jpg', alt: 'Megamontaj rebranding animated project preview' },")
    js = js[:start] + block + js[end:]
    js = replace_once(js, "const ORDER = ['walk-with-me',", "const ORDER = ['megamontaj', 'walk-with-me',", 'order')
    js = replace_once(js, "const AR = {", "const AR = {\n      megamontaj: '16/9',", 'ratio')
    pages.write_text(js)

def finish(slug, page):
    """Index-alias normalisation for published pages, and the development indexing safeguard."""
    page = re.sub(r'\s*<meta name="robots"[^>]*>', '\n  <meta name="robots" content="noindex, nofollow" />', page, count=1)
    if slug in PUB['published']:
        script = ("\n  <script>\n    if (window.location.pathname.endsWith('/index.html')) {\n"
                  "      window.location.replace(window.location.pathname.slice(0, -10) + window.location.search + window.location.hash);\n"
                  "    }\n  </script>")
        page = re.sub(r'(<link rel="canonical"[^>]*>)', lambda m: m[1] + script, page, count=1)
    return page

def write_page(slug, page):
    target = ROOT / slug / 'index.html' if slug else ROOT / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(re.sub(r'[ \t]+$', '', page, flags=re.M))

def main():
    sys.dont_write_bytecode = True
    build_scripts()
    built = {}
    for source in sorted([SRC / 'index.html', *SRC.glob('*/index.html')]):
        slug = '' if source.parent == SRC else source.parent.name
        if slug.startswith('archive'):
            continue
        built[slug] = rewrite_html(source)
    sys.path.insert(0, str(HERE))
    import new_pages, seo, phase04, phase05, phase06, manifest
    phase05.enrich_assets(ROOT)
    built['megamontaj'] = new_pages.megamontaj(ROOT, built['dream-ville-software'])
    built['visual-identity-art-direction'] = new_pages.visual_identity(ROOT, built['services'])
    not_found = new_pages.not_found(ROOT, built['services'])
    for slug, page in built.items():
        write_page(slug, finish(slug, page))
    subprocess.run(['node', str(HERE / 'prerender_work.js'), str(ROOT)], check=True)
    # Enrichment layers run once all markup exists.
    pages = {slug: (ROOT / slug / 'index.html').read_text() for slug in built}
    pages = seo.enrich_all(ROOT, pages)
    pages = phase04.enrich_all(ROOT, {**pages, '404': not_found})
    pages = phase05.enrich_all(ROOT, pages)
    pages = phase06.enrich_all(ROOT, pages)
    (ROOT / '404.html').write_text(pages.pop('404'))
    for slug, page in pages.items():
        write_page(slug, page)
    urls = ''.join(f'  <url>\n    <loc>{ORIGIN}/{s + "/" if s else ""}</loc>\n  </url>\n' for s in PUB['published'])
    (HERE / 'sitemap.production.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + '</urlset>\n')
    # dependency-map.json is an INPUT (the record of every input kept outside _source/v2): the build reads it and never rewrites it.
    missing = sorted(k for k in DEPS if k not in DEPMAP)
    if missing:
        raise SystemExit('Inputs missing from scripts/migration/dependency-map.json (add them deliberately): ' + ', '.join(missing))
    report = {k: DEPMAP[k] for k in DEPS}
    manifest.write(ROOT)
    counts = {}
    for item in report.values():
        counts.setdefault(item['strategy'], [0, 0]); counts[item['strategy']][0] += 1; counts[item['strategy']][1] += item['bytes']
    print(len(built), 'pages;', len(report), 'external dependencies')
    for k, v in counts.items():
        print(f'  {k}: {v[0]} files, {v[1] / 1e6:.1f} MB')

main()
