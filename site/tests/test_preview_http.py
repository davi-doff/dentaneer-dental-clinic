import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class PreviewHTTPTests(unittest.TestCase):
    def test_redirect_query_and_true_404(self):
        server = ROOT / 'tools/serve-preview.py'
        self.assertTrue(server.exists(), 'Redirect-capable preview server is missing')
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            (target / 'index.html').write_text('<h1>Home</h1>', encoding='utf-8')
            (target / '404.html').write_text('<h1>Not found</h1>', encoding='utf-8')
            (target / '_redirects').write_text('/home / 301\n', encoding='utf-8')
            with socket.socket() as listener:
                listener.bind(('127.0.0.1', 0))
                port = listener.getsockname()[1]
            proc = subprocess.Popen([sys.executable, str(server), '--directory', directory, '--port', str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                opener = build_opener(NoRedirect)
                base = f'http://127.0.0.1:{port}'
                for _ in range(100):
                    if proc.poll() is not None:
                        self.fail(proc.stderr.read().decode('utf-8', errors='replace'))
                    try:
                        with opener.open(base, timeout=1) as response:
                            self.assertIn('noindex', response.headers['X-Robots-Tag'])
                        break
                    except OSError:
                        time.sleep(.05)
                else:
                    self.fail('Preview server did not start')
                with self.assertRaises(HTTPError) as redirect:
                    opener.open(base + '/home?utm_source=test')
                self.assertEqual(redirect.exception.code, 301)
                self.assertEqual(redirect.exception.headers['Location'], '/?utm_source=test')
                with self.assertRaises(HTTPError) as missing:
                    opener.open(base + '/not-a-page')
                self.assertEqual(missing.exception.code, 404)
                self.assertIn(b'Not found', missing.exception.read())
                with self.assertRaises(HTTPError) as private:
                    opener.open(base + '/_redirects')
                self.assertEqual(private.exception.code, 404)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                proc.stderr.close()


if __name__ == '__main__':
    unittest.main()
