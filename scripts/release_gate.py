#!/usr/bin/env python3
"""Mandatory production gate. Judges the exact files intended for deployment and changes nothing.

python3 scripts/release_gate.py                 the commit at HEAD (exported with git archive)
python3 scripts/release_gate.py --ref <commit>  any other commit
python3 scripts/release_gate.py --dir <folder>  a prepared deployment folder, as it stands
Exit code 0 only if every check passes. Local files only: live HTTP behaviour is not covered.
"""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
import importlib.util, shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO / 'scripts/migration'))
import checks, manifest
spec = importlib.util.spec_from_file_location('check_seo', REPO / 'scripts/check-seo.py')
check_seo = importlib.util.module_from_spec(spec); spec.loader.exec_module(check_seo)

def main(args):
    with tempfile.TemporaryDirectory() as tmp:
        if args[:1] == ['--dir'] and len(args) == 2:
            site, label = Path(args[1]).resolve(), f'folder {args[1]}'
        elif not args or (args[0] == '--ref' and len(args) == 2):
            ref = args[1] if args else 'HEAD'
            sha = subprocess.run(['git', '-C', str(REPO), 'rev-parse', '--verify', ref + '^{commit}'], capture_output=True, text=True, check=True).stdout.strip()
            site, label = Path(tmp) / 'site', f'commit {sha}'
            archive = Path(tmp) / 'site.tar'
            subprocess.run(['git', '-C', str(REPO), 'archive', '-o', str(archive), sha], check=True)
            with tarfile.open(archive) as tar:
                tar.extractall(site)
        else:
            raise SystemExit(__doc__)
        print('Release gate:', label)
        if not (site / 'scripts/migration/publication.json').is_file():
            print('FAIL  not a MOND 2.0 deployment root')
            return 1
        results = checks.run(checks.Site(site, REPO), True)
        results.append(('generated files match the build manifest', manifest.differences(site)))
        localized = subprocess.run([sys.executable, '-B', str(site / 'scripts/check-localization.py')], capture_output=True, text=True)
        results.append(('Romanian language pairs and unchanged form contracts', [] if localized.returncode == 0 else (localized.stdout + localized.stderr).splitlines()[:25]))
        try:
            errors, n, m = check_seo.validate(site, 'production')
        except Exception as e:
            errors, n, m = [f'could not be evaluated: {e!r}'], '?', '?'
        results.append((f'URL consolidation and legacy redirects ({n} pages, {m} redirects)', errors))
        run = subprocess.run([sys.executable, '-B', str(site / 'scripts/check-site.py')], capture_output=True, text=True)
        results.append(('local reference check (check-site.py)', [] if run.returncode == 0 else (run.stdout + run.stderr).splitlines()[:20]))
    failed = False
    for name, problems in results:
        failed |= bool(problems)
        print('FAIL ' if problems else 'PASS ', name)
        for p in problems[:25]:
            print('        ', p)
        if len(problems) > 25:
            print(f'         … {len(problems) - 25} more')
    print('RELEASE BLOCKED' if failed else 'RELEASE FILES PASS (live HTTP not verified)')
    return 1 if failed else 0

sys.exit(main(sys.argv[1:]))
