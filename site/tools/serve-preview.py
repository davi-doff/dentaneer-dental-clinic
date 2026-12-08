"""Serve the built preview on loopback, including explicit legacy redirects."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


class PreviewHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('X-Robots-Tag', 'noindex, nofollow')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def send_head(self):
        url = urlsplit(self.path)
        path = unquote(url.path)
        if any(part.startswith('.') or part.startswith('_') for part in path.split('/') if part):
            self.send_error(404)
            return None
        rules = Path(self.directory) / '_redirects'
        if rules.exists():
            for line in rules.read_text(encoding='utf-8').splitlines():
                fields = line.split()
                if len(fields) == 3 and path == fields[0] and fields[1].startswith('/') and not fields[1].startswith('//'):
                    self.send_response(int(fields[2]))
                    self.send_header('Location', quote(fields[1], safe='/') + ('?' + url.query if url.query else ''))
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return None
        target = Path(self.translate_path(self.path)).resolve()
        if not target.is_relative_to(Path(self.directory).resolve()):
            self.send_error(404)
            return None
        if target.is_dir() and not (target / 'index.html').exists():
            self.send_error(404)
            return None
        if not target.exists():
            custom = Path(self.directory) / '404.html'
            if custom.is_file():
                body = custom.read_bytes()
                self.send_response(404)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                if self.command != 'HEAD':
                    self.wfile.write(body)
                return None
        return super().send_head()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=Path(__file__).resolve().parents[1] / 'dist')
    parser.add_argument('--port', type=int, default=4318)
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error('Build the site before serving it')
    server = ThreadingHTTPServer(('127.0.0.1', args.port), partial(PreviewHandler, directory=str(args.directory.resolve())))
    print(f'Preview: http://127.0.0.1:{server.server_port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
