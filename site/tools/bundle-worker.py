"""Bundle the prepared public files into the Sites Worker ESM deployment format."""
import base64
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'


def bundle():
    home = (DIST / 'index.html').read_text(encoding='utf-8')
    if 'noindex,nofollow' in home or 'article-dialog' in home:
        raise ValueError('Prepare the public launch before bundling; draft output is not deployable')
    files = [p for p in DIST.rglob('*') if p.is_file() and 'server' not in p.relative_to(DIST).parts and not any(x.startswith(('.', '_')) for x in p.relative_to(DIST).parts)]
    referenced = '\n'.join(p.read_text(encoding='utf-8') for p in files if p.suffix in {'.html', '.css', '.js'})
    assets = {}
    types={'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'application/javascript; charset=utf-8','.txt':'text/plain; charset=utf-8','.xml':'application/xml; charset=utf-8','.jpg':'image/jpeg','.png':'image/png','.svg':'image/svg+xml','.ico':'image/x-icon','.webp':'image/webp'}
    for path in files:
        relative = path.relative_to(DIST).as_posix()
        if relative.startswith('assets/') and relative not in referenced:
            continue
        data = path.read_bytes()
        content_type = 'image/png' if data.startswith(b'\x89PNG\r\n\x1a\n') else types[path.suffix]
        assets['/' + relative] = {'body':base64.b64encode(data).decode('ascii'),'type':content_type,'size':len(data)}
    source=(ROOT / 'worker/router.mjs').read_text(encoding='utf-8')
    source+='\nconst publicFiles='+json.dumps(assets,separators=(',',':'))+';\nexport default createHandler(publicFiles);\n'
    target=DIST / 'server/index.js'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(source,encoding='utf-8')
    print(json.dumps({'files':len(assets),'worker_bytes':len(source.encode()),'gzip_bytes':len(gzip.compress(source.encode()))}))


if __name__ == '__main__':
    bundle()
