#!/usr/bin/env python3
"""Generate crawlable Romanian pages from the English pages and reviewed translations."""
import hashlib
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://www.mondstudio.co'
PUBLICATION = ROOT / 'scripts/migration/publication.json'
TRANSLATIONS = json.loads((ROOT / 'data/ro.json').read_text())
SLUGS = json.loads(PUBLICATION.read_text())['published']
PATHS = {'/' + (s + '/' if s else '') for s in SLUGS}


def translate(value):
    key = ' '.join(value.split())
    if key in TRANSLATIONS:
        return TRANSLATIONS[key]
    if key.startswith('View '):
        return 'Vezi ' + key[5:]
    if key.endswith(' images'):
        return 'Imagini ' + key[:-7]
    return value


def local_url(value):
    url = urlsplit(value)
    if (not url.netloc or url.netloc == 'www.mondstudio.co') and url.path in PATHS:
        return urlunsplit((url.scheme, url.netloc, '/ro' + url.path, url.query, url.fragment))
    return value


def schema(value):
    if isinstance(value, dict):
        # The studio and people remain the same real-world entities across languages.
        if value.get('@type') in ('ProfessionalService', 'Person', 'PostalAddress', 'City'):
            return value
        return {k: ('ro' if k == 'inLanguage' else schema(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [schema(v) for v in value]
    if isinstance(value, str):
        if value == ORIGIN + '/#organization':
            return value
        return translate(local_url(value))
    return value


class Romanian(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.output = []
        self.script = False
        self.structured = False
        self.style = False

    def handle_decl(self, value):
        self.output.append('<!' + value + '>')

    def handle_comment(self, value):
        self.output.append('<!--' + value + '-->')

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        self.script = tag == 'script' or self.script
        self.style = tag == 'style' or self.style
        self.structured = tag == 'script' and values.get('type') == 'application/ld+json'
        raw = self.get_starttag_text()
        for key, value in attrs:
            if value is None:
                continue
            updated = value
            if key == 'lang' and tag == 'html':
                updated = 'ro'
            elif key == 'data-root':
                updated = '/ro/'
            elif key in ('href', 'data-href') and not values.get('hreflang'):
                updated = local_url(value)
            elif tag == 'meta' and values.get('property') == 'og:url':
                updated = local_url(value)
            elif key in ('aria-label', 'placeholder', 'title', 'alt', 'data-lead', 'data-body', 'data-cat', 'data-project'):
                updated = translate(value)
            elif key == 'content' and tag == 'meta' and (values.get('name') == 'description' or values.get('property', '').startswith('og:') or values.get('name', '').startswith('twitter:')):
                updated = translate(value)
            if updated != value:
                raw = re.sub(r'(\b' + re.escape(key) + r'=)(["\']).*?\2', lambda m: m[1] + '"' + escape(updated, quote=True) + '"', raw, count=1, flags=re.S)
        self.output.append(raw)

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        self.output.append('</' + tag + '>')
        if tag == 'script':
            self.script = self.structured = False
        if tag == 'style':
            self.style = False

    def handle_data(self, value):
        if self.structured:
            value = json.dumps(schema(json.loads(value)), ensure_ascii=False, separators=(',', ':'))
        elif not self.script and not self.style:
            key = ' '.join(value.split())
            if key in TRANSLATIONS:
                value = re.sub(r'\S(?:[\s\S]*\S)?', lambda _: escape(TRANSLATIONS[key], quote=False), value, count=1)
        self.output.append(value)


def selector(path, language):
    en, ro = path, '/ro' + path
    current = lambda lang: ' aria-current="true"' if lang == language else ''
    return ('<span class="foot__language" role="group" aria-label="' + ('Limbă' if language == 'ro' else 'Language') + '">'
            f'<a href="{en}" hreflang="en" lang="en"{current("en")}>EN</a>'
            ' / '
            f'<a href="{ro}" hreflang="ro" lang="ro"{current("ro")}>RO</a></span>')


def main():
    runtime = '''// Romanian UI strings; page content is translated in the static HTML.
(() => {
  const strings = DICTIONARY;
  const t = (text) => strings[text.trim().replace(/\\s+/g, ' ')] || text;
  const url = (href) => href === '/privacy/' || href === '/start-a-project/' ? '/ro' + href : href;
  const translate = (root) => {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.textContent.trim()) node.textContent = t(node.textContent);
    }
    root.querySelectorAll('[aria-label], a[href]').forEach((el) => {
      if (el.hasAttribute('aria-label')) el.setAttribute('aria-label', t(el.getAttribute('aria-label')));
      if (el.hasAttribute('href')) el.setAttribute('href', url(el.getAttribute('href')));
    });
  };
  window.MONDLocale = { t, url, translate };
})();
'''.replace('DICTIONARY', json.dumps(TRANSLATIONS, ensure_ascii=False, separators=(',', ':')))
    runtime_path = ROOT / 'assets/site/locale-ro.js'
    runtime_path.write_text(runtime)
    version = hashlib.sha256(runtime.encode()).hexdigest()[:10]
    for slug in SLUGS:
        page = ROOT / slug / 'index.html'
        path = '/' + (slug + '/' if slug else '')
        text = page.read_text()
        # Keep generation repeatable when the English page already has a selector.
        text = re.sub(r'\s*<link rel="alternate" hreflang="(?:en|ro|x-default)"[^>]+>', '', text)
        text = re.sub(r'<span class="foot__language".*?</a></span>', '', text)
        alternates = ''.join(f'\n  <link rel="alternate" hreflang="{lang}" href="{ORIGIN}{url}" />' for lang, url in [('en', path), ('ro', '/ro' + path), ('x-default', path)])
        text = re.sub(r'\s*</head>', alternates + '\n</head>', text)
        text = re.sub(r'(<p class="foot__legal">)\s*', lambda m: m[1] + '\n          ' + selector(path, 'en') + '\n          ', text)
        page.write_text(text)
        parser = Romanian()
        parser.feed(text)
        localized = ''.join(parser.output)
        localized = localized.replace('id="brand-strategy-title">Strategie <span>Strategie</span>', 'id="brand-strategy-title">Strategie <span>de brand</span>')
        localized = localized.replace('id="graphic-packaging-title">Design grafic și <span>Design de ambalaj</span>', 'id="graphic-packaging-title">Design grafic și <span>de ambalaj</span>')
        localized = re.sub(r'<span class="foot__language".*?</a></span>', selector(path, 'ro'), localized)
        localized = localized.replace('</head>', f'  <script src="/assets/site/locale-ro.js?v={version}"></script>\n</head>')
        # EN and RO stay separate pages; neither uses language-based redirects.
        destination = ROOT / 'ro' / slug / 'index.html'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(localized)
    publication = json.loads(PUBLICATION.read_text())
    publication['translations'] = {'ro': SLUGS}
    PUBLICATION.write_text(json.dumps(publication, ensure_ascii=False, indent=2) + '\n')
    urls = [ORIGIN + path for path in ['/' + (s + '/' if s else '') for s in SLUGS]]
    urls += [ORIGIN + '/ro' + path for path in ['/' + (s + '/' if s else '') for s in SLUGS]]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{url}</loc></url>\n' for url in urls) + '</urlset>\n'
    for path in ('sitemap.xml', 'scripts/migration/sitemap.production.xml'):
        (ROOT / path).write_text(sitemap)
    print(f'Generated {len(SLUGS)} Romanian pages and reciprocal language links.')


if __name__ == '__main__':
    main()
