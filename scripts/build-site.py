#!/usr/bin/env python3
"""Build the production files from _source/ in a temporary copy; compare them; optionally write them.

python3 scripts/build-site.py                  rebuild in a temp copy and compare with the working tree (writes nothing)
python3 scripts/build-site.py --baseline       compare with the production baseline (_source/baseline, commit 3554eeb)
python3 scripts/build-site.py --diff FILE      also print a unified diff for FILE (repeatable) when it differs
python3 scripts/build-site.py --out DIR        keep the rebuilt copy in DIR (must not exist yet)
python3 scripts/build-site.py --clean-first    delete the generated outputs from the temp copy before building (proves they are rebuilt from sources)
python3 scripts/build-site.py --write          controlled write: copy the rebuilt generated files into the working tree.
                                               Refuses if a generated file has uncommitted changes (override: --force).

Pipeline, run only inside the temporary copy:
  1. scripts/migration/build_v2.py                 pages and assets from _source/v2
  2. scripts/migration/set_indexing.py production  robots values and sitemap.xml
  3. scripts/localize.py                           Romanian pages from data/ro.json
  4. manifest write                                scripts/migration/build-manifest.json
Exit code 0 only if every compared file is identical. Local files only; nothing is published.
"""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
import difflib, hashlib, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTECTED = ('_source/', 'scripts/', 'data/', 'assets/site/media/', 'assets/images/', 'assets/fonts/', 'assets/icons/', 'media/', '.github/')   # never written by --write, even with --force
GENERATED_IN_TOOLING = ('scripts/migration/build-manifest.json', 'scripts/migration/sitemap.production.xml')   # outputs that live next to the tooling
TOOLING = ('scripts/', 'README.md', 'AGENTS.md', 'CLAUDE.md', 'requirements-build.txt', '.github/', '_source/')   # build tooling and notes: not generated output
KEEP = ('scripts/migration/build-manifest.json', 'scripts/migration/dependency-map.json', 'scripts/migration/sitemap.production.xml')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def tree(root):
    out = {}
    for p in root.rglob('*'):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and not p.is_symlink() and not rel.startswith(('.git/', '.snapshots/', '.venv/', 'venv/')) and '__pycache__' not in rel and p.name != '.DS_Store':
            out[rel] = sha(p)
    return out

def blocked(paths):
    """Paths --write must never touch, not even with --force: authoritative sources and static assets."""
    return [k for k in paths if k.startswith(PROTECTED) and k not in GENERATED_IN_TOOLING]

def generated(name):
    return name in KEEP or not name.startswith(TOOLING)

def clean_outputs(site):
    """Remove everything the pipeline generates, from the temporary copy only. assets/site/media holds static originals and stays."""
    import json
    pub = json.loads((site / 'scripts/migration/publication.json').read_text())
    slugs = pub['published'] + pub['unpublished']
    victims = [site / s / 'index.html' for s in slugs] + [site / 'ro' / s / 'index.html' for s in pub['translations']['ro']]
    victims += [site / '404.html', site / 'sitemap.xml', site / 'scripts/migration/sitemap.production.xml', site / 'scripts/migration/build-manifest.json']
    victims += [p for p in (site / 'assets/site').rglob('*') if p.is_file() and 'assets/site/media/' not in p.as_posix()]
    for p in victims:
        p.unlink(missing_ok=True)

def run(site, *cmd):
    subprocess.run([sys.executable, '-B', '-X', 'utf8', *cmd], cwd=site, check=True, capture_output=True, text=True)

def main(args):
    baseline, write, force = '--baseline' in args, '--write' in args, '--force' in args
    show = [args[i + 1] for i, a in enumerate(args) if a == '--diff']
    keep = Path(args[args.index('--out') + 1]).resolve() if '--out' in args else None
    if keep and keep.exists():
        raise SystemExit(f'{keep} already exists')
    tmp = Path(tempfile.mkdtemp())
    site = tmp / 'site'
    shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns('.git', '.snapshots', '__pycache__', '.venv', 'venv'))
    if '--clean-first' in args:
        clean_outputs(site)
    try:
        run(site, 'scripts/migration/build_v2.py')
        run(site, 'scripts/migration/set_indexing.py', 'production')
        run(site, 'scripts/localize.py')
        run(site, '-c', 'import sys; sys.path.insert(0, "scripts/migration"); import manifest, pathlib; manifest.write(pathlib.Path("."))')
    except subprocess.CalledProcessError as error:
        print('FAIL build step:', ' '.join(error.cmd[-3:]), '\n', (error.stderr or error.stdout)[-1500:])
        shutil.rmtree(tmp)
        return 1
    built = tree(site)
    if baseline:
        saved = {}
        for line in (ROOT / '_source/baseline/tracked-files.sha256').read_text().splitlines():
            digest, name = line.split(None, 1)
            saved[name.strip().strip('"')] = digest
        wanted = {k: v for k, v in saved.items() if generated(k)}
        label = 'production baseline 3554eeb'
    else:
        wanted = {k: v for k, v in tree(ROOT).items() if generated(k)}
        label = 'working tree'
    different = sorted(k for k, v in wanted.items() if built.get(k) != v)
    extra = sorted(k for k in built if k not in wanted and generated(k))
    print(f'Rebuilt {len(built)} files; compared {len(wanted)} generated or published files with the {label}.')
    for k in different[:60]:
        print('  DIFFERENT/MISSING', k)
    for k in extra[:60]:
        print('  EXTRA', k)
    for name in show:
        if name in different and (site / name).is_file() and (ROOT / name).is_file():
            old = (ROOT / name).read_text(errors='replace').splitlines(keepends=True)
            new = (site / name).read_text(errors='replace').splitlines(keepends=True)
            sys.stdout.writelines(list(difflib.unified_diff(old, new, f'working/{name}', f'rebuilt/{name}', n=1))[:120])
    ok = not different and not extra
    print('PASS: rebuild is identical' if ok else f'FAIL: {len(different)} different or missing, {len(extra)} extra')
    if write and not baseline:
        protected = blocked(different + extra)
        if protected:
            print('REFUSED: the build must never write authoritative sources or static assets (even with --force):\n' + '\n'.join(protected))
            return 1
        if (ROOT / '.git').exists():
            dirty = subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain', '--', *different], capture_output=True, text=True).stdout.strip()
        else:
            dirty = 'no .git folder: uncommitted changes cannot be detected'
        if dirty and not force:
            print('REFUSED: generated files have uncommitted changes (use --force after review):\n' + dirty)
            ok = False
        else:
            for k in different + extra:
                if (site / k).is_file():
                    (ROOT / k).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(site / k, ROOT / k)
            print(f'WROTE {len(different) + len(extra)} generated files into the working tree.')
            ok = True
    if keep:
        shutil.move(str(site), str(keep))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
