import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class PublicLaunchTests(unittest.TestCase):
    def fixture(self, directory, approved):
        root = Path(directory) / 'site'
        for folder in ['content', 'templates', 'static', 'tools']:
            shutil.copytree(ROOT / folder, root / folder)
        path = root / 'content/site.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['release_approved'] = approved
        path.write_text(json.dumps(data), encoding='utf-8')
        return root

    def run_launch(self, root):
        script = root / 'tools/prepare-launch.py'
        self.assertTrue(script.exists(), 'Launch preparation is not implemented')
        return subprocess.run([sys.executable, str(script)], capture_output=True, text=True, encoding='utf-8')

    def test_launch_keeps_verified_information_and_excludes_unreviewed_medical_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory, True)
            result = self.run_launch(root)
            self.assertEqual(result.returncode, 0, result.stderr)
            out = root / 'dist'
            page = BeautifulSoup((out / 'index.html').read_text(encoding='utf-8'), 'html.parser')
            self.assertEqual(len(page.select('.doctor-card')), 8)
            self.assertEqual(len(page.select('#reviews blockquote')), 3)
            self.assertEqual(len(page.select('.faq-item')), 2)
            self.assertFalse(page.select('#articles,.article-dialog,.preview-bar,.pending-label'))
            self.assertEqual(page.select_one('meta[name="robots"]')['content'], 'index,follow')
            self.assertTrue(all(a['href'] == 'https://lin.ee/PQXEHQ5' for a in page.select('.service-card .card-pill')))
            self.assertFalse((out / 'services').exists())
            self.assertEqual(list((out / 'articles').rglob('*.html')), [out / 'articles/index.html'])
            self.assertNotIn('Disallow: /', (out / 'robots.txt').read_text())
            self.assertNotIn('X-Robots-Tag', (out / '_headers').read_text())
            self.assertNotIn('/services/', (out / 'sitemap.xml').read_text())
            self.assertFalse(json.loads((root / 'content/editorial-drafts.json').read_text(encoding='utf-8'))['approved_for_publication'])

    def test_launch_requires_owner_release_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory, False)
            result = self.run_launch(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('release approval', result.stderr.lower())
            self.assertFalse((root / 'dist/index.html').exists())
