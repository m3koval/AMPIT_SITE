#!/usr/bin/env python3
"""Regression: server libraries must never become downloadable static files."""
import functools
import importlib.util
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import threading
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_dist', ROOT / 'scripts/build_dist.py')
assert spec is not None and spec.loader is not None
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
config = json.loads((ROOT / 'vercel.json').read_text())
assert config['outputDirectory'] == 'dist'
assert config['buildCommand'] == 'python3 scripts/build_dist.py'
builder.build()
expected = {p.relative_to(ROOT) for p in builder.public_files()}
actual = {p.relative_to(builder.DIST) for p in builder.DIST.rglob('*') if p.is_file()}
assert actual == expected
for relative in actual:
    assert (ROOT / relative).read_bytes() == (builder.DIST / relative).read_bytes()
tracked = subprocess.check_output(['git', 'ls-files'], cwd=ROOT, text=True).splitlines()
for name in tracked:
    p = Path(name)
    if p.suffix == '.html' or p.parts[0] in {'fonts', 'images'}:
        assert p in actual, f'Existing public asset lost: {name}'
for name in ['lib', 'api', 'docs', 'tests', 'scripts', '.git', '.env', 'gitignore', '_headers', 'vercel.json']:
    assert not (builder.DIST / name).exists(), name
# Dependencies remain in the uploaded source tree for Vercel's function tracing.
subprocess.run(['node', '-e', "for (const name of ['cal-book','cal-slots','email-trust-check','lead','mcp','poll']) { if (typeof require('./api/'+name) !== 'function') throw Error(name); }"], cwd=ROOT, check=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(builder.DIST)))
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
try:
    for path in ['/', '/assessment.html', '/email-trust-check.html', '/managed-it-charlotte/', '/poll/', '/funnel.js']:
        assert urlopen(base + path).status == 200, path
    for path in ['/lib/http-security.js', '/lib/lead-alert.js', '/lib/email-dns.js', '/.env', '/.git/config', '/gitignore', '/docs/claims-matrix.md', '/scripts/build_dist.py']:
        try:
            urlopen(base + path)
            raise AssertionError(f'Internal file publicly available: {path}')
        except HTTPError as error:
            assert error.code == 404, path
finally:
    server.shutdown()
    server.server_close()
print(f'PASS: {len(actual)} unchanged public files; private routes 404; all six API modules load. Local static server, not a Vercel deployment test.')
