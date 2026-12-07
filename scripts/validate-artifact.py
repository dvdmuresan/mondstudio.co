#!/usr/bin/env python3
"""Validate a public artifact made by make-public-artifact.py. Local only: no network, no deployment, no form submission.

python3 scripts/validate-artifact.py DIR

1  file set equals the public policy; no internal path; hashes equal the working tree
2  public files that existed in the production baseline are byte-identical to it
3  local references resolve inside the artifact alone (check-site logic, run on DIR)
4  cache-busting ?v= hashes, canonical/hreflang/sitemap URLs, fonts, robots, CNAME
5  gates that need the tooling (release_gate, check-seo, check-localization, check-migration) run on a sandbox = artifact + internal files
6  local HTTP server rooted at the artifact: public pages answer 200 with identical bytes, internal paths answer 404"""
import locale, os, sys
if sys.flags.utf8_mode == 0 and locale.getpreferredencoding(False).lower().replace('-', '') != 'utf8':
    os.execv(sys.executable, [sys.executable, '-X', 'utf8', *sys.argv])   # files are UTF-8 whatever the locale is
import hashlib, http.server, importlib.util, functools, re, shutil, subprocess, sys, tempfile, threading, urllib.error, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import policy

ROOT = policy.ROOT
results = []

def record(name, problems):
    results.append((name, list(problems)))

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main(args):
    if len(args) != 1 or not Path(args[0]).is_dir():
        raise SystemExit(__doc__)
    art = Path(args[0]).resolve()
    files = policy.walk(art)
    expected = set(policy.public_files())
    # 1
    problems = [f'missing: {f}' for f in sorted(expected - set(files))] + [f'unexpected: {f}' for f in sorted(set(files) - expected)]
    internal = [f for f in files if f.startswith(('_source/', 'scripts/', 'data/', '.github/', '.snapshots/', '.git/')) or f in ('AGENTS.md', 'CLAUDE.md', 'README.md', '.gitignore')]
    problems += [f'internal file in artifact: {f}' for f in internal]
    problems += [f'differs from working tree: {f}' for f in files if f in expected and sha(art / f) != sha(ROOT / f)]
    record(f'1 artifact = public policy ({len(files)} files), no internal path, equals working tree', problems)
    # 2
    baseline = ROOT / '_source/baseline/tracked-files.sha256'
    problems = []
    if baseline.exists():
        for line in baseline.read_text().splitlines():
            if not line.strip():
                continue
            digest, name = line.split(None, 1); name = name.strip()
            if policy.classify(name)[1] and (art / name).is_file() and sha(art / name) != digest:
                problems.append('differs from production baseline: ' + name)
    else:
        problems.append('baseline hash list missing')
    record('2 public files equal the production baseline', problems)
    # 3
    spec = importlib.util.spec_from_file_location('check_site', ROOT / 'scripts/check-site.py')
    cs = importlib.util.module_from_spec(spec); spec.loader.exec_module(cs)
    cs.ROOT = art
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cs.main()
    record('3 local references resolve inside the artifact: ' + buf.getvalue().strip().splitlines()[-1][:90], [] if code == 0 else buf.getvalue().splitlines()[:15])
    # 4
    problems = []
    versioned = {'v2.css', 'v2.js', 'v2-pages.css', 'v2-pages.js', 'v2-contact.js', 'inquiry/inquiry.js'}
    pages = [f for f in files if f.endswith('index.html') or f == '404.html']
    for page in pages:
        text = (art / page).read_text()
        for m in re.finditer(r'/assets/site/([A-Za-z0-9_./-]+)\?v=([0-9a-f]{10})', text):
            if m[1] in versioned and sha(art / 'assets/site' / m[1])[:10] != m[2]:
                problems.append(f'stale cache version in {page}: {m[1]}')
        for m in re.finditer(r'<link rel="(?:canonical|alternate)"[^>]*href="(https://www\.mondstudio\.co[^"]*)"', text):
            path = m[1].replace('https://www.mondstudio.co', '').split('#')[0] or '/'
            target = art / path.lstrip('/')
            if not (target.is_file() or (target / 'index.html').is_file()):
                problems.append(f'{page}: canonical/hreflang target missing: {path}')
    sitemap = (art / 'sitemap.xml').read_text()
    for loc in re.findall(r'<loc>https://www\.mondstudio\.co([^<]*)</loc>', sitemap):
        if not ((art / loc.lstrip('/')).is_file() or (art / loc.lstrip('/') / 'index.html').is_file()):
            problems.append('sitemap URL has no page: ' + loc)
    if 'sitemap.xml' not in (art / 'robots.txt').read_text():
        problems.append('robots.txt does not name the sitemap')
    if (art / 'CNAME').read_text().strip() != 'www.mondstudio.co':
        problems.append('CNAME is not www.mondstudio.co')
    for font in ('assets/fonts/mona-sans-variable.woff2', 'assets/fonts/atkinson-hyperlegible-mono.woff2'):
        if not (art / font).is_file():
            problems.append('font missing: ' + font)
    record('4 cache versions, canonical/hreflang/sitemap targets, robots, CNAME, fonts', problems)
    # 5
    with tempfile.TemporaryDirectory() as tmp:
        sandbox = Path(tmp) / 'sandbox'
        shutil.copytree(art, sandbox)
        for rel in policy.walk():
            if not policy.classify(rel)[1]:
                (sandbox / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / rel, sandbox / rel)
        for name, cmd in (('release_gate.py --dir', ['scripts/release_gate.py', '--dir', str(sandbox)]),
                          ('check-seo.py', [str(sandbox / 'scripts/check-seo.py')]),
                          ('check-localization.py', [str(sandbox / 'scripts/check-localization.py')]),
                          ('check-migration.py --production', [str(sandbox / 'scripts/check-migration.py'), '--production'])):
            script = cmd if cmd[0] != 'scripts/release_gate.py' else [str(sandbox / 'scripts/release_gate.py')] + cmd[1:]
            run = subprocess.run([sys.executable, '-B', *script], cwd=sandbox, capture_output=True, text=True)
            tail = (run.stdout + run.stderr).strip().splitlines()
            record(f'5 {name} on artifact + internal overlay', [] if run.returncode == 0 else tail[-8:])
    # 6
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(art))
    handler.log_message = lambda *a, **k: None
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(art)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{server.server_address[1]}'
    def get(path):
        try:
            with urllib.request.urlopen(base + path, timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b''
    problems = []
    for rel in sorted(expected):
        url = '/' + rel
        if rel.endswith('index.html'):
            url = '/' + rel[:-len('index.html')]
        code, body = get(url)
        if code != 200 or hashlib.sha256(body).hexdigest() != sha(art / rel):
            problems.append(f'{url}: HTTP {code} or bytes differ')
    internal_urls = ['/_source/', '/_source/v2/index.html', '/scripts/', '/scripts/migration/dependency-map.json', '/scripts/build-site.py', '/data/ro.json',
                     '/data/media-library.json', '/AGENTS.md', '/CLAUDE.md', '/README.md', '/.github/workflows/indexnow.yml', '/.snapshots/', '/.git/config', '/.gitignore',
                     '/scripts/migration/build-manifest.json', '/_source/baseline/tracked-files.sha256']
    for url in internal_urls:
        code, _ = get(url)
        if code != 404:
            problems.append(f'internal path answers {code}: {url}')
    server.shutdown()
    record(f'6 local server from the artifact: {len(expected)} public URLs 200 and byte-identical, {len(internal_urls)} internal paths 404', problems)
    failed = False
    for name, problems in results:
        failed |= bool(problems)
        print('FAIL ' if problems else 'PASS ', name)
        for p in problems[:12]:
            print('        ', p)
    print('ARTIFACT FAIL' if failed else 'ARTIFACT PASS (local only: live HTTP, GitHub Pages behaviour and browsers not verified)')
    return 1 if failed else 0

if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
