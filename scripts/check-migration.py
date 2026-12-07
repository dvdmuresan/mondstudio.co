#!/usr/bin/env python3
"""Migration checks for the MOND 2.0 deployment root. Local files only; says nothing about live HTTP.

python3 scripts/check-migration.py                      development state of the working tree
python3 scripts/check-migration.py --production         launch indexing applied to a temporary copy
python3 scripts/check-migration.py --rebuild [source]   raw development build twice in a temporary copy (source defaults to _source);
                                                        the production reproducibility check is scripts/build-site.py
"""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
import importlib.util, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/migration'))
sys.dont_write_bytecode = True
import checks, manifest, set_indexing
spec = importlib.util.spec_from_file_location('check_seo', ROOT / 'scripts/check-seo.py')
check_seo = importlib.util.module_from_spec(spec); spec.loader.exec_module(check_seo)

args = sys.argv[1:]
tmp = Path(tempfile.mkdtemp())
site = tmp / 'site'

if args[:1] == ['--rebuild']:
    source = str(Path(args[1]).resolve()) if len(args) > 1 else str(ROOT / '_source')
    shutil.copytree(ROOT, site, symlinks=True)
    results, snapshots = [], [manifest.current(ROOT)]
    for _ in range(2):
        subprocess.run([sys.executable, '-B', str(site / 'scripts/migration/build_v2.py'), source], check=True, capture_output=True)
        snapshots.append(manifest.current(site))
    for label, a, b in (('rebuild equals working tree', 0, 1), ('second rebuild equals first', 1, 2)):
        diff = sorted(k for k in snapshots[a].keys() | snapshots[b].keys() if snapshots[a].get(k) != snapshots[b].get(k))
        results.append((f'{label} ({len(snapshots[b])} generated files)', diff))
elif args in ([], ['--production']):
    production = bool(args)
    shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns('.git'))
    results = [('no manual edits to generated files since the last build', manifest.differences(ROOT))]
    if production:
        set_indexing.apply('production', site)
    results += checks.run(checks.Site(site, ROOT), production)
    try:
        errors, n, m = check_seo.validate(site, 'production' if production else 'development')
    except Exception as e:
        errors, n, m = [f'could not be evaluated: {e!r}'], '?', '?'
    results.append((f'check-seo ({n} pages, {m} redirects)', errors))
else:
    raise SystemExit(__doc__)

shutil.rmtree(tmp)
failed = False
for name, problems in results:
    failed |= bool(problems)
    print('FAIL ' if problems else 'PASS ', name)
    for p in problems:
        print('        ', p)
sys.exit(1 if failed else 0)
