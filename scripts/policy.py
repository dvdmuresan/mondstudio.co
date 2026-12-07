"""File classification and public-artifact policy: the single place that says what each file is and whether it is published.
Used by scripts/inventory.py, scripts/make-public-artifact.py and scripts/verify-build.py. Local only; reads no network, no Git."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = ('.git', '.snapshots', '__pycache__', 'node_modules', '.venv', 'venv')

# Files nothing in the published site references (Phase 09/10/11 audits). Still published until the owner approves deletion.
LEGACY = (
    'assets/css/home-services.css', 'assets/css/mobile-footer.css', 'assets/css/services.css', 'assets/css/site-common.css',
    'assets/icons/about-wordmark.svg', 'assets/icons/mond-logo-black.svg', 'assets/images/posters/dream-ville-testimonial.webp',
    'assets/images/previews/digital-design.jpg', 'assets/images/team/milan-janky.jpg', 'assets/js/home-services.js',
    'assets/js/media-playback.js', 'marty-restaurants/sanity-lightbox.js', 'walk-with-me/sanity-lightbox.js',
    'media/videos/home/dream-ville-client-testimonial-animation.mp4', 'start-a-project/inquiry.css',
    'start-a-project/shell.css', 'start-a-project/shell.js',
)
GENERATED_INTERNAL = ('scripts/migration/build-manifest.json', 'scripts/migration/sitemap.production.xml')
FIXED_PUBLIC = ('CNAME', 'robots.txt', 'BingSiteAuth.xml', '123ebf8fb85a4a0e8b1548473569d5fe.txt')
DOCS = ('README.md', 'AGENTS.md', 'CLAUDE.md', 'scripts/migration/README.md', '_source/inherited-pages/README.md')

# (category, published, rule-name) for each path, first match wins.
def classify(rel):
    if rel in DOCS:
        return 'Documentation', False
    if rel.endswith(('-OFL.txt', '-LICENSE.txt', 'LICENSE.txt')) and not rel.startswith(('_source/', 'scripts/')):
        return 'Licensing', True
    if rel in LEGACY:
        return 'Legacy asset', True
    if rel in GENERATED_INTERNAL:
        return 'Generated output', False
    if rel.startswith('_source/baseline/') or rel.startswith('.github/') or rel in ('.gitignore', 'requirements-build.txt'):
        return 'Internal tooling', False
    if rel.startswith('_source/v2/assets/'):
        return 'Authoritative static asset', False
    if rel.startswith('_source/') or rel.startswith('data/'):
        return 'Authoritative source', False
    if rel.startswith('scripts/'):
        if rel.endswith('.py') or rel.endswith('.js') and not rel.startswith(('scripts/migration/phase04/', 'scripts/migration/phase06-assets/')):
            return 'Internal tooling', False
        if rel.endswith('.yml'):
            return 'Internal tooling', False
        return 'Authoritative source', False       # json inputs, phase04/ and phase06-assets/ copied by the build
    if rel.startswith('assets/site/media/'):
        return 'Authoritative static asset', True
    if rel.startswith('assets/site/') or rel == '404.html' or rel == 'sitemap.xml' or re.fullmatch(r'(?:[^/]+/)*index\.html', rel):
        return 'Generated output', True
    if rel in FIXED_PUBLIC or re.fullmatch(r'[^/]+\.html', rel) or rel in ('favicon.ico', 'apple-touch-icon.png'):
        return ('Generated output' if rel in ('favicon.ico', 'apple-touch-icon.png') else 'Authoritative static asset'), True
    if rel.startswith(('assets/', 'media/', 'start-a-project/')):
        return 'Authoritative static asset', True
    return 'UNCLASSIFIED', False

def walk(root=ROOT):
    out = []
    for p in sorted(Path(root).rglob('*')):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and not p.is_symlink() and not any(part in SKIP_DIRS for part in rel.split('/')) and p.name != '.DS_Store':
            out.append(rel)
    return out

def public_files(root=ROOT):
    return [r for r in walk(root) if classify(r)[1]]
