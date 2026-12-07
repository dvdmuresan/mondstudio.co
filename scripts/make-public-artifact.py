#!/usr/bin/env python3
"""Build the public deployment artifact: only the files the browser needs, nothing internal.

python3 scripts/make-public-artifact.py --out DIR [--no-verify] [--manifest FILE]   (FILE: sha256sum list of the artifact; write it outside DIR)

DIR must not exist and must not be inside the repository (except .snapshots/). The files come from the working tree after
`build-site.py` has confirmed the tree equals a fresh rebuild (skip with --no-verify). What counts as public is decided only by
scripts/policy.py. Nothing is deployed or pushed; the artifact is a local folder."""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import policy

ROOT = policy.ROOT

def main(args):
    if '--out' not in args:
        raise SystemExit(__doc__)
    out = Path(args[args.index('--out') + 1]).resolve()
    if out.exists():
        raise SystemExit(f'{out} already exists')
    if ROOT in out.parents and not str(out).startswith(str(ROOT / '.snapshots')):
        raise SystemExit('Write the artifact outside the repository (or under .snapshots/)')
    if '--no-verify' not in args:
        run = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/build-site.py')], capture_output=True, text=True)
        if run.returncode:
            raise SystemExit('The working tree is not a clean rebuild; run build-site.py and fix it first:\n' + run.stdout[-1500:])
    files = policy.public_files()
    unclassified = [f for f in policy.walk() if policy.classify(f)[0] == 'UNCLASSIFIED']
    if unclassified:
        raise SystemExit('Unclassified files (add a rule to scripts/policy.py): ' + ', '.join(unclassified[:10]))
    for rel in files:
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dest)
    manifest = {rel: hashlib.sha256((out / rel).read_bytes()).hexdigest() for rel in files}
    if '--manifest' in args:
        # sha256sum format: check later with `cd DIR && sha256sum -c MANIFEST`
        Path(args[args.index('--manifest') + 1]).write_text(''.join(f'{digest}  {rel}\n' for rel, digest in sorted(manifest.items())))
    print(f'Public artifact: {len(files)} files, {sum((out / r).stat().st_size for r in files) / 1e6:.1f} MB -> {out}')
    return 0

if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
