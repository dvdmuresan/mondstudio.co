"""Hashes of every generated file, so manual edits to build output are detected."""
import hashlib, json

def files(root):
    pub = json.loads((root / 'scripts/migration/publication.json').read_text())
    pages = [root / s / 'index.html' for s in pub['published'] + pub['unpublished']]
    # Translated pages are written by scripts/localize.py, after the first manifest writes of a clean build.
    pages += [p for p in (root / language / s / 'index.html' for language, slugs in pub.get('translations', {}).items() for s in slugs) if p.is_file()]
    assets = [p for p in (root / 'assets/site').rglob('*') if p.is_file() and not p.name.startswith('.')]
    return sorted(pages + assets + [root / '404.html', root / 'scripts/migration/sitemap.production.xml'])

def current(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files(root)}

def write(root):
    (root / 'scripts/migration/build-manifest.json').write_text(json.dumps(current(root), indent=1, ensure_ascii=False) + '\n')

def differences(root):
    saved = json.loads((root / 'scripts/migration/build-manifest.json').read_text())
    now = current(root)
    return sorted(k for k in saved.keys() | now.keys() if saved.get(k) != now.get(k))
