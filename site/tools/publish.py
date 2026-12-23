"""Create a static public release and send it only from the main deployment job."""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import runpy
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
HOST = 'www.dentaneerclinic.com'
INDEX_BYTES = 16384


def build_release(revision):
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Expected a full Git commit SHA')
    with tempfile.TemporaryDirectory() as work:
        out = Path(work) / 'public'
        runpy.run_path(str(ROOT / 'tools/prepare-launch.py'))['prepare'](out)
        paths = sorted(p for p in out.rglob('*') if p.is_file()
                       and not any(part.startswith(('_', '.')) for part in p.relative_to(out).parts))
        references = '\n'.join(p.read_text(encoding='utf-8') for p in paths if p.suffix in {'.html', '.css', '.js'})
        index = {}
        payload = bytearray()
        for path in paths:
            name = path.relative_to(out).as_posix()
            if name.startswith('assets/') and name not in references:
                continue
            data = path.read_bytes()
            entry = [INDEX_BYTES + len(payload), len(data)]
            if data.startswith(b'\x89PNG\r\n\x1a\n'):
                entry.append('image/png')
            index['/' + name] = entry
            payload.extend(data)
        head = json.dumps({'revision': revision, 'files': index}, separators=(',', ':')).encode()
        if len(head) > INDEX_BYTES or INDEX_BYTES + len(payload) > 24 * 1024 * 1024:
            raise ValueError('Release exceeds server limits')
        print(f'Public release {revision} contains {len(index)} files')
        return head.ljust(INDEX_BYTES) + payload, index


def request(method, path, **kwargs):
    # Keep the upload credential on the fixed HTTPS origin, including on redirects.
    connection = http.client.HTTPSConnection(HOST, timeout=60)
    try:
        connection.request(method, path, **kwargs)
        response = connection.getresponse()
        return response.status, response.headers, response.read()
    finally:
        connection.close()


def matches_public_file(path, content, expected):
    if content == expected:
        return True
    if path != '/':
        return False
    # Cloudflare may append a per-request challenge script just before </body>.
    prefix, closing, suffix = expected.rpartition(b'</body>')
    if not closing or not content.startswith(prefix) or not content.endswith(closing + suffix):
        return False
    extra = content[len(prefix):-len(closing + suffix)]
    return (extra.startswith(b'<script>') and extra.endswith(b'</script>')
            and extra.count(b'</script>') == 1 and b'window.__CF$cv$params=' in extra
            and b'/cdn-cgi/challenge-platform/' in extra)


def publish(revision, package, files):
    if os.environ.get('GITHUB_REF') != 'refs/heads/main' or os.environ.get('GITHUB_EVENT_NAME') not in {'push', 'workflow_dispatch'}:
        raise ValueError('Deploy only from main on push or manual dispatch')
    token = os.environ['DENTANEER_DEPLOY_TOKEN']
    if not token:
        raise ValueError('Missing deployment key')
    status, _, body = request('POST', '/_deploy', body=package,
                              headers={'X-Dentaneer-Key': token, 'Content-Type': 'application/octet-stream'})
    if status != 200 or json.loads(body)['revision'] != revision:
        raise RuntimeError(f'Upload failed (HTTP {status})')
    for path, name in [('/', '/index.html'), ('/styles.css', '/styles.css'), ('/assets/source-01.jpg', '/assets/source-01.jpg')]:
        start, size = files[name][:2]
        for attempt in range(4):
            status, headers, content = request('GET', path + '?verify=' + revision)
            if (status == 200 and headers.get('X-Dentaneer-Revision') == revision
                    and matches_public_file(path, content, package[start:start+size])):
                break
            if attempt == 3:
                raise RuntimeError(f'Live verification failed for {path} (HTTP {status})')
            time.sleep(2)
    print(f'Verified https://{HOST}/ at {revision}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deploy', action='store_true')
    parser.add_argument('--revision', default=os.environ.get('GITHUB_SHA'))
    args = parser.parse_args()
    package, files = build_release(args.revision)
    print('Package SHA-256', hashlib.sha256(package).hexdigest())
    if args.deploy:
        publish(args.revision, package, files)
