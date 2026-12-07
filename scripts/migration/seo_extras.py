"""SEO additions from the 4 December 2026 audit: icons, consistent titles, breadcrumbs, skip link, smaller About photo on phones."""
import json
import re
import shutil
from pathlib import Path

ORIGIN = 'https://www.mondstudio.co'
ASSETS = Path(__file__).with_name('phase06-assets')
ICONS = ('<link rel="icon" href="/favicon.ico" sizes="48x48" />\n  '
         '<link rel="icon" type="image/png" sizes="192x192" href="/assets/icons/icon-192.png" />\n  '
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png" />')
SKIP_CSS = '''
/* keyboard users can jump past the navigation */
.skip-link { position: fixed; left: var(--gutter); top: -100px; z-index: 100; padding: 10px 14px; border-radius: var(--radius-s); background: #0c0c0d; color: #fff; font-size: 13px; }
.skip-link:focus { top: 10px; }
main#main:focus { outline: none; }
'''
LANGUAGE_CSS = '''
/* Footer language links stay on one line in both footer layouts. */
.foot__language { display: inline-flex; align-items: center; gap: .35em; margin-bottom: 16px; }
.foot__language a { display: inline-flex; align-items: center; min-height: 24px; text-decoration: none; }
.foot__language a[aria-current] { text-decoration: underline; text-underline-offset: .15em; }
'''
LANGUAGE_PAGES_CSS = '''
/* Romanian action labels need room to wrap on narrow screens. */
html:lang(ro) .about-touch__actions, html:lang(ro) .call-card__actions { flex-wrap: wrap; }
'''
PHOTO = 'src="/assets/images/studio/workspace.jpg"'
SRCSET = ('srcset="/assets/site/img/workspace-960.webp 960w, /assets/site/img/workspace-1600.webp 1600w, '
          '/assets/images/studio/workspace.jpg 3558w" sizes="100vw" ')

def prepare(root):
    shutil.copyfile(ASSETS / 'icon-192.png', root / 'assets/icons/icon-192.png')
    for name in ('favicon.ico', 'apple-touch-icon.png'):
        shutil.copyfile(ASSETS / name, root / name)
    for width in (960, 1600):
        shutil.copyfile(ASSETS / f'workspace-{width}.webp', root / f'assets/site/img/workspace-{width}.webp')
    with (root / 'assets/site/v2.css').open('a') as handle:
        handle.write(SKIP_CSS + LANGUAGE_CSS)
    with (root / 'assets/site/v2-pages.css').open('a') as handle:
        handle.write(LANGUAGE_PAGES_CSS)

def breadcrumbs(page, slug):
    title = re.search(r'<title>(.*?)\s+—\s+MOND:STUDIO</title>', page)
    if '"CreativeWork"' not in page or not title:
        return page
    h1 = re.search(r'<h1[^>]*>\s*(?:<span>)?(.*?)<', page, re.S)
    name = h1[1].strip() if h1 and h1[1].strip() else title[1]
    crumbs = [('Home', f'{ORIGIN}/'), ('Work', f'{ORIGIN}/work/'), (name.replace('&amp;', '&'), f'{ORIGIN}/{slug}/')]
    node = {'@type': 'BreadcrumbList', '@id': f'{ORIGIN}/{slug}/#breadcrumb', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': n, 'item': u} for i, (n, u) in enumerate(crumbs, 1)]}
    blocks = [m for m in re.finditer(r'(<script type="application/ld\+json">)(.*?)(</script>)', page, re.S) if '"CreativeWork"' in m[2]]
    assert len(blocks) == 1, f'Expected one project JSON-LD block: {slug}'
    body = blocks[0][2].rstrip()
    assert '"@graph"' in body and body.endswith(']}'), f'Unexpected JSON-LD shape: {slug}'
    body = body[:-2] + ',' + json.dumps(node, ensure_ascii=False, separators=(',', ':')) + ']}'
    json.loads(body)
    return page[:blocks[0].start(2)] + body + page[blocks[0].end(2):]

def enrich(page, slug):
    page, found = re.subn(r'<link rel="icon"[^>]*>', ICONS, page, count=1)
    assert found == 1, f'Missing icon link: {slug}'
    page = re.sub(r'(<title>[^<]*— )MOND Studio(</title>)', r'\1MOND:STUDIO\2', page)
    page = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content="[^"]*— )MOND Studio(")', r'\1MOND:STUDIO\2', page)
    page = page.replace('<span>Friss KAKAS</span><br />', '<span>Friss KAKAS </span><br />')
    if page.count('<main>') == 1:
        page = page.replace('<main>', '<main id="main" tabindex="-1">')
        page = re.sub(r'(<body[^>]*>)', r'\1\n  <a class="skip-link" href="#main" onclick="document.getElementById(`main`).focus({preventScroll:true})">Skip to content</a>', page, count=1)
    if slug == 'about':
        assert page.count(PHOTO) >= 1
        page = page.replace(PHOTO, SRCSET + PHOTO)
    return breadcrumbs(page, slug)
