#!/usr/bin/env python3
"""Publication switch. `production` is to be run only for the approved launch commit.

python3 scripts/migration/set_indexing.py development|production
"""
import json, re, sys
import manifest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUB = json.loads((HERE / 'publication.json').read_text())

def apply(mode, root=ROOT):
    assert mode in ('development', 'production')
    for slug in PUB['published'] + PUB['unpublished']:
        if mode == 'development':
            value = 'noindex, nofollow'
        else:
            value = PUB['published_robots'] if slug in PUB['published'] else PUB['unpublished_robots']
        path = root / slug / 'index.html'
        text, count = re.subn(r'(<meta name="robots" content=")[^"]*(")', lambda m: m[1] + value + m[2], path.read_text())
        if count != 1:
            raise SystemExit(f'{path}: expected exactly one robots meta, found {count}')
        path.write_text(text)
    if mode == 'production':
        (root / 'sitemap.xml').write_text((HERE / 'sitemap.production.xml').read_text())
    manifest.write(root)

if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in ('development', 'production'):
        raise SystemExit(__doc__)
    apply(sys.argv[1])
    print('Indexing set to', sys.argv[1])
