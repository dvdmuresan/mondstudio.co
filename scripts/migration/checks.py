"""Validation rules shared by check-migration.py (development) and release_gate.py (deployable files).
Standard library plus node only. `site` is the folder being judged; `repo` supplies the pinned baseline."""
import html, json, re, struct, subprocess
import urllib.robotparser
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote
import phase04
import phase05
import phase06

ORIGIN = 'https://www.mondstudio.co'
LEGACY = ['about', 'dream-ville-software', 'friss-kakas', 'intermezzo', 'lesser-of-two-evils', 'maier-jewelry', 'marty-restaurants', 'olivo-bistro', 're-mind', 'walk-with-me', 'work']
UNCHANGED = ['robots.txt', 'CNAME', 'BingSiteAuth.xml', '123ebf8fb85a4a0e8b1548473569d5fe.txt', '.github/workflows/indexnow.yml', 'scripts/indexnow.py'] + [s + '.html' for s in LEGACY]
OG = ['og:type', 'og:site_name', 'og:title', 'og:description', 'og:url', 'og:image', 'og:image:type', 'og:image:width', 'og:image:height', 'og:image:alt']
TW = ['twitter:card', 'twitter:title', 'twitter:description', 'twitter:image', 'twitter:image:alt']


class Site:
    def __init__(self, site, repo):
        self.site, self.repo = Path(site), Path(repo)
        here = self.site / 'scripts/migration'
        self.pub = json.loads((here / 'publication.json').read_text())
        self.cfg = json.loads((here / 'seo.json').read_text())
        self.slugs = self.pub['published'] + self.pub['unpublished']

    def baseline(self, name):
        return subprocess.run(['git', '-C', str(self.repo), 'show', self.pub['baseline'] + ':' + name], capture_output=True, check=True).stdout

    def page(self, slug):
        return (self.site / slug / 'index.html').read_text()

    def url(self, slug):
        return f'{ORIGIN}/{slug + "/" if slug else ""}'

    def exists(self, path):
        """Exact, case-sensitive lookup, independent of the host filesystem."""
        cur = self.site
        for part in Path(unquote(path).lstrip('/')).parts:
            if not cur.is_dir() or part not in {c.name for c in cur.iterdir()}:
                return False
            cur /= part
        return cur.is_file()


def metas(page, key):
    return [html.unescape(v) for v in re.findall(rf'<meta (?:name|property)="{re.escape(key)}" content="([^"]*)"', page)]


def visible(page):
    body = re.sub(r'<(script|style)\b.*?</\1>', ' ', page[page.find('<body'):], flags=re.S)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', body)))


def unchanged(s):
    return [f for f in UNCHANGED if not (s.site / f).is_file() or (s.site / f).read_bytes() != s.baseline(f)]


def references(s):
    bad = []
    code = [s.site / n / 'index.html' for n in s.slugs] + [s.site / '404.html']
    code += [p for p in (s.site / 'assets/site').rglob('*') if p.suffix in ('.js', '.css')]
    for p in code:
        t, name = p.read_text(), p.relative_to(s.site)
        for needle in ('../../', '/Users/', 'file://', 'localhost', '127.0.0.1', 'mondstudio.co/v2/', '"/v2/', "'/v2/", '_migration/'):
            if needle in t:
                bad.append(f'{name} contains development path {needle}')
        refs = set(re.findall(r'''(?:["'(\s,]|https://www\.mondstudio\.co)(/(?:assets|media|data)/[^"'()?#\s,\\]+\.[A-Za-z0-9]+)''', t))
        bad += [f'{name} -> missing or wrong case: {r}' for r in refs if not s.exists(r)]
        if p.suffix == '.html':
            bad += [f'{name} relative reference: {r}' for r in re.findall(r'\s(?:href|src|poster|data-src|data-img|data-href|data-thumb)="([^"]+)"', t)
                    if not r.startswith(('/', '#', 'https://', 'mailto:', 'tel:', 'data:'))]
    return sorted(set(bad))


def head(s):
    bad, titles, descriptions = [], [], []
    for slug in s.slugs:
        t, label = s.page(slug), slug or '/'
        if re.findall(r'<link rel="canonical" href="([^"]*)"', t) != [s.url(slug)]:
            bad.append(f'{label} canonical')
        title, desc = re.findall(r'<title>(.*?)</title>', t, re.S), metas(t, 'description')
        if len(title) != 1 or len(desc) != 1 or not desc[0]:
            bad.append(f'{label} title/description')
        titles += title
        descriptions += desc
        if len(re.findall(r'<h1[\s>]', t)) != 1:
            bad.append(f'{label} h1 count')
        if len(re.findall(r'<main[\s>]', t)) != 1:
            bad.append(f'{label} main landmark')
        if '<html lang="en"' not in t:
            bad.append(f'{label} lang')
        if len(metas(t, 'robots')) != 1 or metas(t, 'googlebot'):
            bad.append(f'{label} needs exactly one robots meta and no googlebot override')
        if 'name="keywords"' in t:
            bad.append(f'{label} meta keywords')
    for kind, values in (('titles', titles), ('descriptions', descriptions)):
        if len(set(values)) != len(values):
            bad.append(f'duplicate {kind}')
    return bad


def jpeg_size(path):
    data, i = path.read_bytes(), 2
    if data[:2] != b'\xff\xd8':
        return None
    while i + 9 < len(data):
        marker, length = data[i + 1], struct.unpack('>H', data[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack('>HH', data[i + 5:i + 9])
            return w, h
        i += 2 + length
    return None


def social(s):
    bad = []
    for slug in s.slugs:
        t, label = s.page(slug), slug or '/'
        for key in OG + TW:
            values = metas(t, key)
            if len(values) != 1 or not values[0]:
                bad.append(f'{label} {key} x{len(values)}')
        if bad and bad[-1].startswith(label + ' '):
            continue
        one = lambda k: metas(t, k)[0]
        if one('og:url') != s.url(slug): bad.append(f'{label} og:url')
        if one('og:site_name') != 'MOND:STUDIO': bad.append(f'{label} og:site_name')
        if one('twitter:card') != 'summary_large_image': bad.append(f'{label} twitter:card')
        for suffix in ('title', 'description', 'image', 'image:alt'):
            if one('twitter:' + suffix) != one('og:' + suffix): bad.append(f'{label} twitter:{suffix} differs')
        image = one('og:image')
        if not image.startswith(ORIGIN + '/'):
            bad.append(f'{label} og:image not an absolute production URL'); continue
        path = image[len(ORIGIN):]
        if not s.exists(path): bad.append(f'{label} og:image missing {path}'); continue
        file = s.site / path.lstrip('/')
        if one('og:image:type') != 'image/jpeg' or jpeg_size(file) != (int(one('og:image:width')), int(one('og:image:height'))):
            bad.append(f'{label} og:image type/dimensions')
        if file.stat().st_size > 600_000: bad.append(f'{label} og:image over 600 kB')
    return bad


def walk(value):
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from walk(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk(v)


def structured_data(s):
    bad, defined, refs = [], {}, []
    for slug in s.slugs:
        t, label, url = s.page(slug), slug or '/', s.url(slug)
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)
        if len(blocks) != (1 if slug in s.pub['published'] else 0):
            bad.append(f'{label} expected {"one" if slug in s.pub["published"] else "no"} JSON-LD block'); continue
        if not blocks:
            continue
        try:
            data = json.loads(blocks[0])
        except ValueError as e:
            bad.append(f'{label} JSON-LD syntax: {e}'); continue
        nodes = data.get('@graph', [])
        if data.get('@context') != 'https://schema.org' or not nodes:
            bad.append(f'{label} JSON-LD context/graph')
        for node in walk(nodes):
            if '@id' in node:
                if not node['@id'].startswith(ORIGIN + '/'): bad.append(f'{label} foreign @id {node["@id"]}')
                if len(node) == 1:
                    refs.append((label, node['@id']))
                else:
                    seen = defined.setdefault(node['@id'], {})
                    for key in ('@type', 'name', 'url'):
                        if key in node and seen.setdefault(key, node[key]) != node[key]:
                            bad.append(f'{label} conflicting {key} for {node["@id"]}')
            if node.get('@type') == 'ProfessionalService' and node.get('@id') != ORIGIN + '/#organization':
                bad.append(f'{label} second studio entity')
            if node.get('@type') in ('AggregateRating', 'Review'):
                bad.append(f'{label} unverified rating/review')
            if node.get('@type') == 'PostalAddress' and node.get('addressLocality') != 'Cluj-Napoca':
                bad.append(f'{label} address outside Cluj-Napoca')
        for node in nodes:
            if node.get('@type') in ('WebPage', 'AboutPage', 'CollectionPage', 'CreativeWork') and node.get('url') != url:
                bad.append(f'{label} {node.get("@type")} url differs from canonical')
        works = [n for n in nodes if n.get('@type') == 'CreativeWork']
        if len(works) != (1 if slug in s.cfg['projects'] else 0):
            bad.append(f'{label} CreativeWork coverage')
        for work in works:
            if work.get('image') != (metas(t, 'og:image') or [None])[0]: bad.append(f'{label} CreativeWork image differs from og:image')
            studio = work.get('creator') == {'@id': ORIGIN + '/#organization'}
            if studio != (s.cfg['projects'][slug]['creator'] == 'studio'): bad.append(f'{label} creator attribution')
            text = visible(t)
            people = [n for k in ('creator', 'contributor', 'producer') for n in walk(work.get(k, [])) if n.get('@type') == 'Person']
            names = [p['name'] for p in people] + work.get('award', []) + [work.get('dateCreated', '')]
            bad += [f'{label} structured value not visible on page: {n}' for n in names if n not in text]
        if slug == 'services':
            names = [n['name'] for n in nodes if n.get('@type') == 'Service']
            if names != s.cfg['services']: bad.append('services: Service entities differ from the seven approved categories')
            text = visible(t)
            bad += [f'services: description not visible: {n["name"]}' for n in nodes if n.get('@type') == 'Service' and n['description'] not in text]
    bad += [f'{label} unresolved @id {i}' for label, i in refs if i not in defined]
    return bad


def indexing(s, production):
    bad = []
    values = {slug: (metas(s.page(slug), 'robots') or [''])[0].replace(' ', '') for slug in s.slugs}
    for slug, value in values.items():
        if production:
            want = s.pub['published_robots' if slug in s.pub['published'] else 'unpublished_robots'].replace(' ', '')
        else:
            want = 'noindex,nofollow'
        if value != want:
            bad.append(f'{slug or "/"} robots is "{value}", expected "{want}"')
    protected = {'macn', 'olivo-bistro'}
    if not protected <= set(s.pub['unpublished']):
        bad.append('protected projects removed from the unpublished list')
    bad += [f'{p} is indexable' for p in protected if 'noindex' not in values.get(p, '')]
    nf = (s.site / '404.html').read_text()
    if not ('content="noindex, follow"' in nf and 'rel="canonical"' not in nf and 'href="/"' in nf and 'http-equiv="refresh"' not in nf):
        bad.append('404 behaviour')
    return bad


def locs(data):
    return [n.text for n in ET.fromstring(data).iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]


def sitemap(s, production):
    bad, want = [], {s.url(x) for x in s.pub['published']}
    want |= {s.url('/'.join(filter(None, (language, slug)))) for language, slugs in s.pub.get('translations', {}).items() for slug in slugs}
    prepared = locs((s.site / 'scripts/migration/sitemap.production.xml').read_bytes())
    if set(prepared) != want or len(prepared) != len(want): bad.append('prepared sitemap differs from published inventory')
    bad += [f'baseline sitemap URL lost: {u}' for u in set(locs(s.baseline('sitemap.xml'))) - want]
    live = (s.site / 'sitemap.xml').read_bytes()
    if production:
        got = locs(live)
        if set(got) != want or len(got) != len(want): bad.append('sitemap.xml differs from published inventory')
        bad += [f'sitemap URL has no page: {u}' for u in got if not (u.startswith(ORIGIN) and s.exists(u[len(ORIGIN):] + 'index.html'))]
    elif live != s.baseline('sitemap.xml'):
        bad.append('root sitemap.xml changed during development')
    return bad


def markup(s):
    alias = "window.location.pathname.endsWith('/index.html')"
    bad = [f'{x or "/"} index.html normalisation' for x in s.slugs if s.page(x).count(alias) != (1 if x in s.pub['published'] else 0)]
    found = sorted(p.parent.name if p.parent != s.site else '' for p in [s.site / 'index.html', *s.site.glob('*/index.html')])
    if found != sorted(s.slugs + list(s.pub.get('translations', {}))): bad.append(f'page folders differ from publication.json: {found}')
    grid = re.search(r'id="work-grid">(.*?)<div class="work-list"', s.page('work'), re.S)
    links = re.findall(r'<a class="work-card" href="([^"]+)"', grid[1]) if grid else []
    js = 'global.window={};require(process.argv[1]);console.log(JSON.stringify(window.MOND_WORK_TAXONOMY.projects))'
    out = subprocess.run(['node', '-e', js, str((s.site / 'assets/js/work-taxonomy.js').resolve())], capture_output=True, text=True, check=True).stdout
    want = {f'/{p["id"]}/' for p in json.loads(out) if p['workLinkEnabled']}
    if set(links) != want or len(links) != len(set(links)): bad.append(f'static Work links {sorted(links)} differ from taxonomy {sorted(want)}')
    return bad


def crawlers(s):
    parser = urllib.robotparser.RobotFileParser()
    parser.parse((s.site / 'robots.txt').read_text().splitlines())
    bots = ['Googlebot', 'Bingbot', 'OAI-SearchBot', 'PerplexityBot', 'ChatGPT-User', 'GPTBot']
    return [f'{b} blocked on {s.url(p)}' for b in bots for p in s.pub['published'] if not parser.can_fetch(b, s.url(p))]


def integrations(s):
    bad = [name for name in ('assets/js/consent-state.js', 'assets/js/google-consent-mode.js')
           if not s.exists('/' + name) or (s.site / name).read_bytes() != s.baseline(name)]
    for slug, page in [(x or '/', s.page(x)) for x in s.slugs] + [('404', (s.site / '404.html').read_text())]:
        for marker in (phase04.STYLESHEET, phase04.SCRIPT, phase04.SETTINGS):
            if page.count(marker) != 1:
                bad.append(f'{slug}: missing or duplicate {marker}')
        if re.search(r'<script\b[^>]+(?:googletagmanager\.com|clarity\.ms|/assets/js/site-common\.js)', page):
            bad.append(f'{slug}: a direct or legacy integration can bypass the consent entry point')
    for name in ('index.js', 'consent-ui.js', 'consent.css', 'google-analytics.js', 'microsoft-clarity.js'):
        source = s.site / 'scripts/migration/phase04' / name
        generated = s.site / phase04.ASSETS / name
        if not source.is_file() or not generated.is_file() or source.read_bytes() != generated.read_bytes():
            bad.append(f'{name}: missing or not generated from the Phase 04 source')
    for name, marker in (
        ('index.js', f'location.origin === "{ORIGIN}"'),
        ('google-analytics.js', 'const measurementId = "G-EHS2KKDC09";'),
        ('microsoft-clarity.js', 'https://www.clarity.ms/tag/z8du4dnxk5'),
    ):
        asset = s.site / phase04.ASSETS / name
        if not asset.is_file() or asset.read_text().count(marker) != 1:
            bad.append(f'{name}: production origin or existing tracking project changed')
    for section, label in phase04.CONTEXT_LINKS.items():
        match = re.search(rf'<section class="svc" id="{section}"[^>]*>(.*?)</section>', s.page('services'), re.S)
        link = phase04.LINK.format(label)
        in_columns = r'<div class="svc__tags svc__capabilities"><ul>.*?</ul><div class="svc__links">' + re.escape(link) + r'</div></div>'
        if not match or not re.search(in_columns, match[1], re.S) or match[1].count(link) != 1:
            bad.append(f'/services/#{section}: expected one arrow-free contextual link inside the capability columns')
    controller = s.site / 'assets/site/inquiry/inquiry.js'
    transport = s.site / 'assets/site/inquiry/submission.js'
    if not controller.is_file() or not transport.is_file():
        bad.append('inquiry: missing controller or transport')
    elif (controller.read_text().count(phase04.SUCCESS_EVENT) != 1 or
          "success.hidden = false;\n      " + phase04.SUCCESS_EVENT not in controller.read_text() or
          "https://formspree.io/f/xgavkowd" not in transport.read_text()):
        bad.append('inquiry: confirmed-success event or approved Formspree endpoint missing')
    return bad


def presentation(s):
    bad = []
    stylesheet = s.site / 'assets/site/v2.css'
    font = s.site / phase05.FONT.lstrip('/')
    if not font.is_file() or font.read_bytes()[:4] != b'wOF2' or not stylesheet.is_file() or phase05.FONT not in stylesheet.read_text():
        bad.append('Mona Sans: losslessly packaged WOFF2 unavailable')
    for slug in ('', 'work', 'about', 'services'):
        if s.page(slug).count('aria-current="page"') != 1:
            bad.append(f'{slug or "/"}: expected one current primary navigation link')
    return bad


def closure(s):
    """Phase 06 owner approvals must survive regeneration."""
    bad = []
    docs = [(x or '/', s.page(x)) for x in s.slugs] + [('404', (s.site / '404.html').read_text())]
    for slug, page in docs:
        if re.search(r'>(?:Behance|Blog)</a>', page) or 'href="#" aria-disabled' in page:
            bad.append(f'{slug}: inactive footer placeholder still rendered')
        if re.search(r'Dorobantilor(?!\+)|(?<!Calea )Dorobanților', page):
            bad.append(f'{slug}: inconsistent studio address')
        if re.search(r'<video[^>]*\bcontrols\b', page):
            bad.append(f'{slug}: native video controls (approved design is the icon control)')
    privacy = s.page('privacy')
    for _, text in phase06.PRIVACY:
        if privacy.count(f'<p>{text}</p>') != 1:
            bad.append(f'privacy: approved wording missing: {text[:50]}')
    for name, css in (('v2.css', phase06.FOOTER_CSS), ('v2-pages.css', phase06.ABOUT_CSS)):
        if (s.site / 'assets/site' / name).read_text().count(css) != 1:
            bad.append(f'{name}: approved Phase 06 rule missing')
    for slug, page in docs:
        if '400546' in page:
            bad.append(f'{slug}: outdated studio postcode')
        if phase06.FONT_WEIGHTS[1] not in page:
            bad.append(f'{slug}: Stack Sans Text 400 not requested')
        if 'mond-mc' in page or 'media-controls' in page:
            bad.append(f'{slug}: video pause control present (owner removed it)')
        for video in re.findall(r'<video[^>]*>', page):
            if not re.search(r'\bloop\b', video):
                bad.append(f'{slug}: video does not loop')
    if f'{phase06.STREET}<br />{phase06.POSTCODE} Cluj-Napoca' not in s.page('about'):
        bad.append('about: confirmed studio address missing')
    if f'"postalCode":"{phase06.POSTCODE}"' not in s.page('').replace('": "', '":"'):
        bad.append('JSON-LD: confirmed postcode missing')
    if re.search(r'Adobe|Typekit', privacy, re.I):
        bad.append('privacy: outdated Adobe Fonts claim')
    if (s.site / 'assets/site/phase06').exists() or 'data-user-paused' in (s.site / 'assets/site/v2.js').read_text():
        bad.append('removed video control assets or hooks still present')
    if phase06.MOBILE_NAV_CSS not in (s.site / 'assets/site/v2.css').read_text() or \
            phase06.MOBILE_NAV_JS not in (s.site / 'assets/site/v2-transition.js').read_text():
        bad.append('mobile header: first-paint fix missing')
    contact = (s.site / 'assets/site/v2-contact.js').read_text()
    menu_js = (s.site / 'assets/site/v2.js').read_text()
    if any(new_label not in menu_js for _, new_label in phase06.MENU_LABELS):
        bad.append('mobile menu: labels not in sentence case')
    if any(new_text not in contact for _, new_text in phase06.CONTACT_PATCHES):
        bad.append('contact card: centred mobile layout or close button missing')
    if phase06.STREET not in contact or 'Dorobantilor<br>' in contact:
        bad.append('contact card: inconsistent studio address')
    return bad


def run(s, production):
    return [
        ('Phase 06 approvals: privacy wording, footer, address, contrast', closure(s)),
        ('verification, robots, IndexNow and 11 legacy redirects identical to the baseline', unchanged(s)),
        ('assets present (case-exact), no development paths', references(s)),
        ('title, description, canonical, h1, main, lang, robots meta', head(s)),
        ('social metadata complete, absolute images, real dimensions', social(s)),
        ('JSON-LD syntax, entity ids, URL alignment, attribution', structured_data(s)),
        (f'{"production" if production else "development"} indexability, protected projects, 404', indexing(s, production)),
        ('sitemap', sitemap(s, production)),
        ('page inventory, index normalisation, static Work links', markup(s)),
        ('contextual links, consent entry points, generated integration assets and inquiry wiring', integrations(s)),
        ('local webfont and primary navigation semantics', presentation(s)),
        ('robots.txt permits search and discovery crawlers', crawlers(s)),
    ]
