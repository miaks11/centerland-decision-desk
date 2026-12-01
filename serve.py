"""Serve Centerland over HTTP. The public service sits behind an HTTPS proxy."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore
import argparse
import json
import os
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SOLVE_SLOTS = BoundedSemaphore(2)
MAX_REQUEST = 20_000
TIMEOUT = 60


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(10)
        super().setup()

    def reply(self, status, data, kind):
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def json_reply(self, status, data):
        self.reply(status, json.dumps(data).encode(), 'application/json')

    def do_GET(self):
        endpoint = urlsplit(self.path).path
        if endpoint in ('/', '/Centerland_Dashboard.html'):
            data = (ROOT / 'files/Centerland_Dashboard.html').read_bytes()
            self.reply(200, data, 'text/html; charset=utf-8')
        elif endpoint == '/api/status':
            self.json_reply(200, {'solver': 'SciPy HiGHS', 'engine': 'Python'})
        else:
            self.reply(404, b'Unknown path', 'text/plain')

    def do_POST(self):
        if self.path != '/api/optimise':
            return self.json_reply(404, {'error': 'Unknown path'})
        if self.headers.get_content_type() != 'application/json':
            return self.json_reply(415, {'error': 'JSON required'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 1 <= length <= MAX_REQUEST:
                return self.json_reply(413, {'error': 'Invalid request size'})
            payload = self.rfile.read(length)
            if not isinstance(json.loads(payload), dict):
                raise ValueError('Expected a JSON object.')
        except (ValueError, TimeoutError):
            return self.json_reply(400, {'error': 'Invalid request body'})
        if not SOLVE_SLOTS.acquire(blocking=False):
            return self.json_reply(503, {'error': 'Solver busy. Retry shortly.'})
        try:
            command = [sys.executable, str(ROOT / 'src/decision.py')]
            child_env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
            result = subprocess.run(command, input=payload, capture_output=True,
                                    timeout=TIMEOUT, env=child_env)
            if result.returncode:
                return self.json_reply(400, {'error': 'Inputs outside solver ranges or no certified solution.'})
            self.reply(200, result.stdout, 'application/json')
        except subprocess.TimeoutExpired:
            self.json_reply(504, {'error': 'Search time limit reached. Try simpler assumptions.'})
        finally:
            SOLVE_SLOTS.release()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', default=os.environ.get('HOST', '127.0.0.1'))
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', '8765')))
    args = parser.parse_args()
    print(f'Listening on {args.host}:{args.port}', flush=True)
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()
