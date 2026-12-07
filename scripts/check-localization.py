#!/usr/bin/env python3
"""Check language pairs, crawlability, footer-only switching and unchanged form contracts."""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ORIGIN = 'https://www.mondstudio.co'


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.lang = None
        self.alternates = {}
        self.canonical = []
        self.links = []
        self.controls = []
        self.selectors = 0
        self.footer = False
        self.bad_selector = False
        self.refresh = False
        self.text = path.read_text()
        self.feed(self.text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang = a.get('lang')
        if tag == 'footer':
            self.footer = True
        if a.get('class') == 'foot__language':
            self.selectors += 1
            self.bad_selector |= not self.footer
        if tag == 'link':
            if a.get('rel') == 'alternate':
                self.alternates[a.get('hreflang')] = a.get('href')
            if a.get('rel') == 'canonical':
                self.canonical.append(a.get('href'))
        if tag == 'meta' and a.get('http-equiv') == 'refresh':
            self.refresh = True
        if tag == 'a':
            self.links.append((a.get('href', ''), a.get('hreflang')))
        if tag in ('input', 'option', 'select', 'form'):
            self.controls.append((tag, tuple((k, a[k]) for k in ('id', 'name', 'type', 'value', 'action', 'method', 'required', 'maxlength') if k in a)))

    def handle_endtag(self, tag):
        if tag == 'footer':
            self.footer = False


def validate(root):
    errors = []
    defined, references = set(), []
    pub = json.loads((root / 'scripts/migration/publication.json').read_text())
    slugs = pub.get('translations', {}).get('ro', [])
    if not slugs:
        return ['Romanian publication inventory is empty']
    paths = {'/' + (s + '/' if s else '') for s in slugs}
    for slug in slugs:
        path = '/' + (slug + '/' if slug else '')
        en = Page(root / slug / 'index.html')
        ro_file = root / 'ro' / slug / 'index.html'
        if not ro_file.is_file():
            errors.append(f'{path}: Romanian page missing')
            continue
        ro = Page(ro_file)
        wanted = {'en': ORIGIN + path, 'ro': ORIGIN + '/ro' + path, 'x-default': ORIGIN + path}
        for language, page, url in [('en', en, ORIGIN + path), ('ro', ro, ORIGIN + '/ro' + path)]:
            label = language + ':' + path
            if page.lang != language or page.alternates != wanted or page.canonical != [url]:
                errors.append(label + ': language, canonical or reciprocal alternates mismatch')
            if page.selectors != 1 or page.bad_selector:
                errors.append(label + ': expected one language selector inside the footer')
            if page.refresh:
                errors.append(label + ': unexpected redirect')
        if en.controls != ro.controls:
            errors.append(path + ': localized form changes control names, values or constraints')
        for href, language in ro.links:
            url = urlsplit(href)
            if not language and url.path in paths and (not url.netloc or url.netloc == 'www.mondstudio.co'):
                errors.append('/ro' + path + ': navigation leaves Romanian section: ' + href)
        if '"inLanguage":"en"' in ro.text:
            errors.append('/ro' + path + ': English structured-data language')
        if not re.search(r'<h1[\s>]', ro.text) or 'content="index, follow"' not in ro.text:
            errors.append('/ro' + path + ': heading or indexability missing')
        if 'We are MOND:STUDIO.' in ro.text:
            errors.append('/ro' + path + ': removed footer sentence returned')
        for page in (en, ro):
            for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page.text, re.S):
                def walk(value):
                    if isinstance(value, dict):
                        if '@id' in value:
                            if len(value) == 1:
                                references.append(value['@id'])
                            else:
                                defined.add(value['@id'])
                        for item in value.values():
                            walk(item)
                    elif isinstance(value, list):
                        for item in value:
                            walk(item)
                walk(json.loads(block))
    errors += ['Unresolved structured-data entity: ' + value for value in sorted(set(references) - defined)]
    if any((root / 'ro' / s / 'index.html').exists() for s in pub['unpublished']):
        errors.append('Protected projects must not get published translations')
    return errors


if __name__ == '__main__':
    problems = validate(Path(__file__).resolve().parents[1])
    print('\n'.join(problems) if problems else 'PASS: language pairs, canonicals, footer selector, local links and form contracts.')
    sys.exit(bool(problems))
