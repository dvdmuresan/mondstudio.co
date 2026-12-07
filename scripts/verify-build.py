#!/usr/bin/env python3
"""Reproducibility and safety tests for the build. Local only; temporary copies only; nothing is written in the repository.

python3 scripts/verify-build.py
  A  independent build     the build opens no file of any other MONDSTUDIO folder (audit hook)
  B  clean-output build    generated outputs deleted in a temp copy, rebuilt from sources, equal to the baseline
  C  deterministic         two separate builds produce identical trees
  D  baseline              rebuild equals the production baseline
  E  portable              the same build from a temporary path containing spaces
  F  Git-independent       build from a copy without a .git folder
  G  source-only           build from a copy holding only sources, static assets and tooling (no generated file, no .git)
  H  network independence  build with no network (empty network namespace when available, otherwise a socket-blocking hook)
  I  clean-operation safety  --clean-first keeps every source and static asset; a missing static input stops the build;
                           --write --force restores generated files and touches nothing else; protected paths are refused
  J  production equivalence  public files equal the baseline; the public artifact builds and validates (scripts/validate-artifact.py)
"""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
import hashlib, importlib.util, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import policy
BUILD = 'scripts/build-site.py'

def build(cwd, *args, env=None, prefix=()):
    r = subprocess.run([*prefix, sys.executable, '-B', BUILD, *args], cwd=cwd, capture_output=True, text=True, env=env)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def tree(root):
    return {r: sha(Path(root) / r) for r in policy.walk(root)}

def copy_repo(dest, keep=lambda rel: True):
    for rel in policy.walk():
        if keep(rel):
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / rel, dest / rel)

def is_generated(rel):
    return policy.classify(rel)[0] == 'Generated output'

results = []
def record(name, problems):
    results.append((name, list(problems)))

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    # A
    hook = tmp / 'hook'; hook.mkdir(); log = tmp / 'opens.log'
    (hook / 'sitecustomize.py').write_text(
        'import sys, os\nLOG = %r\nBUSY = []\ndef h(event, args):\n    if event == "open" and isinstance(args[0], str) and not BUSY:\n'
        '        BUSY.append(1)\n        try:\n            with open(LOG, "a") as f: f.write(os.path.abspath(args[0]) + "\\n")\n        finally:\n            BUSY.pop()\nsys.addaudithook(h)\n' % str(log))
    code, out = build(ROOT, '--baseline', env=dict(os.environ, PYTHONPATH=str(hook)))
    opened = set(log.read_text().splitlines()) if log.exists() else set()
    outside = sorted(p for p in opened if 'MONDSTUDIO' in p and str(ROOT) not in p and not p.startswith(tempfile.gettempdir()))
    record('A independent build (no other MONDSTUDIO folder opened; %d files opened)' % len(opened), [] if code == 0 and not outside else out[-3:] + outside[:10])
    # B
    code, out = build(ROOT, '--clean-first', '--baseline')
    record('B clean-output build equals baseline', [] if code == 0 else out[-12:])
    # C
    one, two = tmp / 'one', tmp / 'two'
    c1, _ = build(ROOT, '--out', str(one)); c2, _ = build(ROOT, '--out', str(two))
    t1, t2 = (tree(one), tree(two)) if one.exists() and two.exists() else ({}, {1: 1})
    diff = sorted(k for k in t1.keys() | t2.keys() if t1.get(k) != t2.get(k))
    record('C deterministic: two builds identical (%d files)' % len(t1), diff[:12] if (c1 or c2 or diff) else [])
    # D
    code, out = build(ROOT, '--baseline')
    record('D rebuild equals production baseline: ' + (out[0] if out else ''), [] if code == 0 else out[-12:])
    # E
    spaced = tmp / 'path with spaces' / 'repo copy'; copy_repo(spaced)
    code, out = build(spaced, '--baseline')
    record('E portable: build from a path with spaces', [] if code == 0 else out[-12:])
    # F
    nogit = tmp / 'no git'; copy_repo(nogit)
    code, out = build(nogit, '--baseline')
    record('F Git-independent: copy has no .git (%s)' % ('present' if (nogit / '.git').exists() else 'absent'), [] if code == 0 and not (nogit / '.git').exists() else out[-12:])
    # G
    src = tmp / 'source only'; copy_repo(src, lambda rel: not is_generated(rel))
    present = sum(1 for r in policy.walk(src) if is_generated(r))
    code, out = build(src, '--baseline')
    record('G source-only: %d of %d files copied, no generated file, no .git' % (len(policy.walk(src)), len(policy.walk())), [] if code == 0 and present == 0 else out[-12:])
    # H
    if subprocess.run(['unshare', '-rn', 'true'], capture_output=True).returncode == 0:
        code, out = build(src, '--baseline', prefix=('unshare', '-rn'))
        mode = 'empty network namespace'
    else:
        blocker = tmp / 'nonet'; blocker.mkdir()
        (blocker / 'sitecustomize.py').write_text('import sys\ndef h(e, a):\n    if e in ("socket.connect", "socket.getaddrinfo", "socket.bind"):\n        raise OSError("network blocked by verify-build")\nsys.addaudithook(h)\n')
        code, out = build(src, '--baseline', env=dict(os.environ, PYTHONPATH=str(blocker)))
        mode = 'socket-blocking hook (Python only; Node not isolated)'
    record('H network independence: build passes with no network (%s)' % mode, [] if code == 0 else out[-12:])
    # I
    problems = []
    cl = tmp / 'cleaned'
    build(ROOT, '--clean-first', '--out', str(cl))
    for rel in policy.walk():
        cat = policy.classify(rel)[0]
        if cat in ('Authoritative source', 'Authoritative static asset', 'Legacy asset', 'Licensing', 'Internal tooling', 'Documentation'):
            if not (cl / rel).is_file() or sha(cl / rel) != sha(ROOT / rel):
                problems.append('--clean-first changed or removed ' + rel)
    guard = tmp / 'guard'; copy_repo(guard)
    media = next(r for r in policy.walk(guard) if r.startswith('assets/site/media/'))
    (guard / media).unlink()
    code, out = build(guard, '--baseline')
    if code == 0 or not any('missing static input' in line for line in out):
        problems.append('a missing static input did not stop the build: ' + media)
    wr = tmp / 'write'; copy_repo(wr)
    before = {r: sha(wr / r) for r in policy.walk(wr) if not is_generated(r)}
    (wr / 'about/index.html').write_text('tampered')
    code, out = build(wr, '--write')
    if code == 0 or (wr / 'about/index.html').read_text() != 'tampered':
        problems.append('--write without --force should refuse when Git cannot confirm a clean tree')
    code, out = build(wr, '--write', '--force')
    if code != 0 or sha(wr / 'about/index.html') != sha(ROOT / 'about/index.html'):
        problems.append('--write --force did not restore the generated page')
    after = {r: sha(wr / r) for r in policy.walk(wr) if not is_generated(r)}
    problems += [f'--write --force touched {r}' for r in before if before[r] != after.get(r)]
    spec = importlib.util.spec_from_file_location('bs', ROOT / BUILD); bs = importlib.util.module_from_spec(spec); spec.loader.exec_module(bs)
    expect = ['_source/v2/index.html', 'assets/site/media/x.webp', 'data/ro.json', 'scripts/a.py', 'assets/images/a.jpg', 'media/a.mp4']
    if bs.blocked(expect + ['about/index.html', 'scripts/migration/build-manifest.json']) != expect:
        problems.append('blocked() does not protect the documented paths')
    record('I clean-operation safety (--clean-first, missing static input, --write/--force limits, protected paths)', problems)
    # J
    art = tmp / 'artifact'
    p1 = subprocess.run([sys.executable, '-B', 'scripts/make-public-artifact.py', '--out', str(art)], cwd=ROOT, capture_output=True, text=True)
    p2 = subprocess.run([sys.executable, '-B', 'scripts/validate-artifact.py', str(art)], cwd=ROOT, capture_output=True, text=True) if p1.returncode == 0 else p1
    lines = (p2.stdout + p2.stderr).strip().splitlines()
    record('J production equivalence: baseline + public artifact built and validated: ' + (lines[-1][:60] if lines else ''), [] if p1.returncode == 0 and p2.returncode == 0 else lines[-14:])
failed = False
for name, problems in results:
    failed |= bool(problems)
    print('FAIL ' if problems else 'PASS ', name)
    for p in problems:
        print('        ', p)
sys.exit(1 if failed else 0)
