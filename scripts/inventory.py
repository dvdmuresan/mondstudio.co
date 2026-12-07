#!/usr/bin/env python3
"""Reproducible file inventory: every file of the working tree, its category, and the counts used elsewhere.

python3 scripts/inventory.py            table by category + reconciliation of the file counts
python3 scripts/inventory.py --check    exit 1 if a file is unclassified (add a rule to scripts/policy.py)
python3 scripts/inventory.py --list CATEGORY   list the files of one category
Local only; works without Git (the tracked-file count is shown only when .git exists)."""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
import collections, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import policy

ROLE = {
    'Authoritative source': ('design source, build inputs and data', '_source/ (except v2/assets), data/, scripts/migration/*.json, phase04/, phase06-assets/', 'edited by hand', 'read by the build', 'not published', 'never removed'),
    'Authoritative static asset': ('hand-kept originals served as they are, and design-source images', 'assets/{images,fonts,icons,css,js}, assets/site/media, media/, root config and redirect stubs, root start-a-project/*, _source/v2/assets', 'themselves (no other original exists)', 'copied or referenced; never regenerated, never deleted by --clean-first or --write', 'published (except _source/v2/assets)', 'never removed without owner approval'),
    'Generated output': ('pages, assets/site, sitemaps, manifest', '*/index.html, ro/, 404.html, sitemap.xml, assets/site/** (except media), root favicons, scripts/migration/{build-manifest.json,sitemap.production.xml}', '_source/v2 + data/ro.json + scripts/migration', 'written by `build-site.py --write`', 'published (manifest and production sitemap are internal)', 'regenerable: removed only in temp copies by --clean-first'),
    'Internal tooling': ('Python scripts, workflows, baseline hashes', 'scripts/*.py, scripts/migration/*.py|js, .github/, _source/baseline/, .gitignore', 'themselves', 'run the build', 'not published', 'never removed'),
    'Documentation': ('instructions and notes', 'README.md, AGENTS.md, CLAUDE.md, scripts/migration/README.md, _source/inherited-pages/README.md', 'themselves', 'not used by the build', 'not published', 'never removed'),
    'Licensing': ('font and library licences', 'assets/fonts/*-OFL.txt, start-a-project/phone-region-LICENSE.txt', 'themselves', 'none', 'published (required by the licences)', 'keep'),
    'Legacy asset': ('published files no page, style or script references', 'see scripts/policy.py LEGACY', 'themselves', 'none', 'published until the owner approves deletion', 'do not delete without separate approval'),
}

def main(args):
    files = policy.walk()
    rows = [(f,) + policy.classify(f) for f in files]
    unclassified = [f for f, c, p in rows if c == 'UNCLASSIFIED']
    if '--list' in args:
        want = args[args.index('--list') + 1]
        print('\n'.join(f for f, c, p in rows if c == want)); return 0
    if '--check' in args:
        print('\n'.join(unclassified) or 'PASS: every file is classified'); return 1 if unclassified else 0
    count, public = collections.Counter(c for _, c, _ in rows), collections.Counter(c for _, c, p in rows if p)
    print(f'{"Category":28}{"files":>6}{"public":>8}   role | authoritative source | build | deployment | cleanup')
    for cat in ROLE:
        r = ROLE[cat]
        print(f'{cat:28}{count[cat]:>6}{public[cat]:>8}   {r[0]} | {r[2]} | {r[3]} | {r[4]} | {r[5]}')
    if unclassified: print('UNCLASSIFIED', len(unclassified), unclassified[:5])
    pub = [f for f, c, p in rows if p]
    print(f'\nTotal files in the working tree: {len(files)}   public artifact: {len(pub)}   internal: {len(files) - len(pub)}')
    baseline = ROOT_BASELINE = Path(__file__).resolve().parents[1] / '_source/baseline/tracked-files.sha256'
    if baseline.exists():
        names = [l.split(None, 1)[1].strip() for l in baseline.read_text().splitlines() if l.strip()]
        tooling = ('scripts/', 'README.md', 'AGENTS.md', 'CLAUDE.md', 'requirements-build.txt', '.github/', '_source/')
        keep = ('scripts/migration/build-manifest.json', 'scripts/migration/dependency-map.json', 'scripts/migration/sitemap.production.xml')
        compared = [n for n in names if n in keep or not n.startswith(tooling)]
        extra = [n for n in compared if not policy.classify(n)[1]]
        print(f'Production baseline (3554eeb) lists {len(names)} tracked files; build-site.py compares {len(compared)} of them '
              f'(everything outside scripts/, docs, .github, _source, plus 3 generated records).')
        print(f'  of those {len(compared)}: {len(compared) - len(extra)} are public artifact files, {len(extra)} are internal records: {", ".join(extra)}')
        missing = [n for n in names if n not in set(files)]
        print(f'  baseline files absent from the tree: {len(missing)} {missing[:3]}')
    if (Path(__file__).resolve().parents[1] / '.git').exists():
        tracked = subprocess.run(['git', '-C', str(Path(__file__).resolve().parents[1]), 'ls-files'], capture_output=True, text=True).stdout.split()
        print(f'Tracked by Git now: {len(tracked)}; untracked or ignored files in the tree: {len(set(files) - set(tracked))}')
    print('Determinism test compares the full rebuilt tree (every file of the working tree: sources, static, tooling and output), not only the 247.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
