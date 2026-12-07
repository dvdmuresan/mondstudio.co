#!/usr/bin/env python3
"""Check URL consolidation and publication controls without network access."""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import json
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://www.mondstudio.co'
UNPUBLISHED = {'/macn/', '/olivo-bistro/'}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.canonical, self.robots, self.og, self.refresh, self.links = [], [], [], [], []
        self.base = None
        self.json_parts = None
        self.schema = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'base':
            self.base = a.get('href')
        if tag == 'link' and 'canonical' in a.get('rel', '').lower().split():
            self.canonical.append(a.get('href'))
        if tag == 'meta':
            if a.get('name', '').lower() in {'robots', 'googlebot'}:
                self.robots.append(a.get('content', '').lower())
            if a.get('property') == 'og:url':
                self.og.append(a.get('content'))
            if a.get('http-equiv', '').lower() == 'refresh':
                self.refresh.append(a.get('content', ''))
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag == 'script' and a.get('type') == 'application/ld+json':
            self.json_parts = []

    def handle_data(self, data):
        if self.json_parts is not None:
            self.json_parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'script' and self.json_parts is not None:
            self.schema.append(json.loads(''.join(self.json_parts)))
            self.json_parts = None


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)


def validate(root=ROOT, mode='production'):
    errors = []
    def require(condition, message):
        if not condition:
            errors.append(message)

    files = [root / 'index.html', *sorted(root.glob('*/index.html')), *sorted(root.glob('ro/*/index.html'))]
    pages = {('/' if p.parent == root else '/' + p.parent.relative_to(root).as_posix() + '/'): Page(p.read_text()) for p in files}
    legacy = {f'/{p.name}': Page(p.read_text()) for p in root.glob('*.html') if p.name not in {'index.html', '404.html'}}
    sitemap = [node.text for node in ET.parse(root / 'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    expected = {ORIGIN + path for path in pages if path not in UNPUBLISHED}
    if mode == 'development':  # the root sitemap stays at the baseline until production indexing is applied
        expected -= {ORIGIN + '/walk-with-me/'}
    require(len(sitemap) == len(set(sitemap)), 'Duplicate sitemap URL')
    require(set(sitemap) == expected, 'Sitemap must contain exactly the published canonical pages')
    require(UNPUBLISHED <= pages.keys(), 'Missing protected unpublished page')
    for path, page in pages.items():
        canonical = ORIGIN + path
        require(page.canonical == [canonical], f'{path}: expected one canonical {canonical}')
        require(page.og == [canonical], f'{path}: expected one matching og:url')
        noindex = any({'noindex', 'none'} & set(re.split(r'[\s,]+', value)) for value in page.robots)
        expected_noindex = path in UNPUBLISHED if mode == 'production' else True
        require(noindex == expected_noindex, f'{path}: unexpected indexability for {mode}')
        require(not page.refresh, f'{path}: preferred page must not meta-refresh')
    for path, page in legacy.items():
        target = path[:-5] + '/'
        require(target in pages, f'{path}: missing redirect destination')
        require(page.canonical == [ORIGIN + target], f'{path}: incorrect redirect canonical')
        require(not page.robots, f'{path}: use redirect/canonical consolidation, not robots exclusion')
        require(page.refresh == ['0; url=' + target], f'{path}: expected instant direct meta refresh')
        require(page.links == [target], f'{path}: incorrect fallback link')
        text = (root / path.lstrip('/')).read_text()
        require(f'window.location.replace("{target}")' in text, f'{path}: incorrect JavaScript destination')
    for path, page in {**pages, **legacy}.items():
        base = urljoin(ORIGIN + path, page.base or '')
        for value in page.links + [v for obj in page.schema for v in strings(obj)]:
            url = urlsplit(urljoin(base, value))
            if url.hostname not in {'mondstudio.co', 'www.mondstudio.co'}:
                continue
            require(url.scheme == 'https' and url.netloc == 'www.mondstudio.co', f'{path}: nonpreferred origin {value}')
            target = url.path
            if target in legacy or target.endswith('/index.html'):
                require(False, f'{path}: legacy internal page URL {value}')
            elif target.rstrip('/') + '/' in pages:
                require(target in pages, f'{path}: missing trailing slash {value}')
    require('noindex' in (root / '404.html').read_text(), '404 must remain noindex')
    require((root / 'CNAME').read_text().strip() == 'www.mondstudio.co', 'Unexpected custom domain')
    robots = (root / 'robots.txt').read_text()
    require('Sitemap: ' + ORIGIN + '/sitemap.xml' in robots, 'Incorrect robots sitemap reference')
    require(not re.search(r'^Disallow:\s*/\s*$', robots, re.M | re.I), 'Site blocked by robots.txt')
    return errors, len(pages), len(legacy)


if __name__ == '__main__':
    mode = 'development' if sys.argv[1:] == ['--development'] else 'production'
    if sys.argv[1:] not in ([], ['--development']):
        sys.exit('usage: check-seo.py [--development]')
    errors, pages, legacy = validate(mode=mode)
    if errors:
        print('\n'.join(errors))
        sys.exit(1)
    print(f'PASS ({mode}): {pages} preferred pages, {legacy} legacy redirects; canonical, sitemap, URL references and publication controls consistent.')
