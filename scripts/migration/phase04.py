"""Persistent contextual links, consent assets and inquiry event wiring."""
import re
import hashlib
import shutil
from pathlib import Path

ASSETS = 'assets/site/phase04'
STYLESHEET = f'<link rel="stylesheet" href="/{ASSETS}/consent.css" />'
VERSION = hashlib.sha256((Path(__file__).parent / 'phase04/index.js').read_bytes()).hexdigest()[:10]
SCRIPT = f'<script type="module" src="/{ASSETS}/index.js?v={VERSION}"></script>'
SETTINGS = ('<button type="button" id="mond-consent-open" aria-haspopup="dialog" '
            'aria-controls="mond-consent-settings" hidden>Cookie Settings</button>')
CONTEXT_LINKS = {'visual-identity': 'Explore Visual Identity', 'art-direction': 'Explore Art Direction'}
LINK = '<a class="btn" href="/visual-identity-art-direction/">{}</a>'
SUCCESS_EVENT = "form.dispatchEvent(new Event('mond:inquiryaccepted'));"


def insert(page, anchor, replacement):
    assert page.count(anchor) == 1, f'Phase 04 expected exactly one: {anchor}'
    return page.replace(anchor, replacement)


def contextual_links(page):
    for section, label in CONTEXT_LINKS.items():
        pattern = rf'(<section class="svc" id="{section}"[^>]*>)(.*?)(</section>)'
        def place_in_columns(match):
            body, count = re.subn(
                r'<ul class="svc__tags">(.*?)</ul>',
                lambda group: (
                    '<div class="svc__tags svc__capabilities"><ul>' + group[1] + '</ul>'
                    '<div class="svc__links">' + LINK.format(label) + '</div></div>'
                ), match[2], flags=re.S)
            assert count == 1, f'Contextual link: expected one set of capability columns in {section}'
            return match[1] + body + match[3]
        page, count = re.subn(pattern, place_in_columns, page, flags=re.S)
        assert count == 1, f'Contextual link: service section {section} changed'
    return page


def enrich_all(root, pages):
    target = root / ASSETS
    target.mkdir(parents=True, exist_ok=True)
    for source in sorted(Path(__file__).with_name('phase04').iterdir()):
        if source.suffix in ('.js', '.css'):
            shutil.copyfile(source, target / source.name)
    controller = root / 'assets/site/inquiry/inquiry.js'
    anchor = '      success.hidden = false;'
    controller.write_text(insert(controller.read_text(), anchor, anchor + '\n      ' + SUCCESS_EVENT))
    pages['services'] = contextual_links(pages['services'])
    result = {}
    for slug, page in pages.items():
        page = insert(page, '</head>', f'  {STYLESHEET}\n  {SCRIPT}\n</head>')
        legal = '<p class="foot__legal">'
        page = insert(page, legal, legal + '\n          ' + SETTINGS)
        result[slug] = page
    return result
