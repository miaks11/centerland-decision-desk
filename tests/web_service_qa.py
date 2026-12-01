"""Test the actual HTTP endpoint with a fresh Python optimisation per request."""
import json
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


class WebApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        cls.base = f'http://127.0.0.1:{port}'
        cls.server = subprocess.Popen(
            [sys.executable, str(ROOT / 'serve.py'), '--host', '0.0.0.0', '--port', str(port)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        cls.addClassCleanup(cls.server.wait, 10)
        cls.addClassCleanup(cls.server.terminate)
        for _ in range(120):
            try:
                with urlopen(cls.base + '/api/status', timeout=1):
                    return
            except (URLError, TimeoutError):
                if cls.server.poll() is not None:
                    break
                time.sleep(.05)
        raise RuntimeError('HTTP service failed to start.')

    def solve(self, payload):
        request = Request(self.base + '/api/optimise', data=json.dumps(payload).encode(),
                          headers={'Content-Type': 'application/json'}, method='POST')
        with urlopen(request, timeout=65) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers.get('Cache-Control'), 'no-store')
            return json.load(response)

    def test_application_and_engine(self):
        with urlopen(self.base, timeout=5) as response:
            self.assertIn(b'Centerland decision desk', response.read())
        with urlopen(self.base + '/api/status', timeout=5) as response:
            self.assertEqual(json.load(response)['engine'], 'Python')

    def test_reference_and_half_risk(self):
        a = self.solve({})
        forecast = json.loads((ROOT / 'outputs/analysis.json').read_text())['forecast']
        b = self.solve({'p': [v['linear'] / 2 for v in forecast]})
        self.assertEqual((a['site_count'], b['site_count']), (22, 8))
        self.assertAlmostEqual(a['obj'], 54.527229, places=5)
        self.assertAlmostEqual(b['obj'], 30.483061, places=5)
        self.assertTrue(all(payment <= 1.5 + 1e-8 for payment in a['cash'] + b['cash']))

    def test_invalid_forecast(self):
        with self.assertRaises(HTTPError) as error:
            self.solve({'p': [0, 1]})
        self.assertEqual(error.exception.code, 400)
        error.exception.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
