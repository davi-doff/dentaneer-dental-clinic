import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


class SiteBuildTests(unittest.TestCase):
    def fixture(self, directory):
        root = Path(directory) / 'site'
        for name in ['content', 'tools', 'templates', 'static']:
            shutil.copytree(ROOT / name, root / name)
        return root

    def approve_fixture(self, root):
        path = root / 'content/site.json'
        site = json.loads(path.read_text(encoding='utf-8'))
        site['release_approved'] = True
        path.write_text(json.dumps(site), encoding='utf-8')
        for name in ['services.json', 'editorial-drafts.json']:
            path = root / 'content' / name
            content = json.loads(path.read_text(encoding='utf-8'))
            content.update(approved_for_publication=True, reviewed_by='Fixture reviewer', reviewed_on='2026-12-08')
            path.write_text(json.dumps(content), encoding='utf-8')

    def run_fixture(self, root, mode):
        return subprocess.run([sys.executable, str(root / 'tools/build-site.py'), '--mode', mode], capture_output=True, text=True, encoding='utf-8')

    def build(self, directory, mode='preview'):
        builder = ROOT / 'tools/build-site.py'
        self.assertTrue(builder.exists(), 'Site builder has not been implemented')
        return subprocess.run([sys.executable, str(builder), '--output', str(directory), '--mode', mode], capture_output=True, text=True, encoding='utf-8')

    def test_owner_confirmed_clinic_data(self):
        path = ROOT / 'content/site.json'
        self.assertTrue(path.exists(), 'Confirmed clinic content is missing')
        site = json.loads(path.read_text(encoding='utf-8'))
        self.assertEqual(site['clinic']['phone'], '061-6245053')
        self.assertEqual(site['clinic']['maps_url'], 'https://maps.app.goo.gl/ErVh54UezWfu4Br77')
        self.assertEqual(site['clinic']['weekday_hours'], ['12:00', '20:00'])
        self.assertEqual(site['clinic']['weekend_hours'], ['09:00', '18:00'])
        self.assertEqual(site['doctors'][0]['name'], 'อนุธิดา ฝั้นสาย')
        self.assertEqual(site['doctors'][0]['qualification'], 'ทันตแพทย์วุฒิบัตรสาขาทันตกรรมทั่วไปขั้นสูง')
        self.assertTrue(all(d['confirmed'] for d in site['doctors']))
        self.assertEqual(site['clinic']['line_url'], 'https://lin.ee/PQXEHQ5')

    def test_live_clinic_roster_and_additional_services(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.build(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            home = BeautifulSoup((Path(directory) / 'index.html').read_text(encoding='utf-8'), 'html.parser')
            self.assertIn('วัชรภูมิ อัจฉริยวงศ์', home.select_one('#doctor-name-2').get_text())
            self.assertIn('ศศิพิมล ธาตุอินจันทร์', home.select_one('#doctor-name-7').get_text())
            card = home.select_one('#doctor-name-7').find_parent('article')
            self.assertEqual(card.select_one('img')['src'], 'assets/source-22.jpg')
            self.assertIn('ทันตกรรมเด็ก', card.get_text())
            self.assertIn('ทันตกรรมประดิษฐ์', home.select_one('#doctor-profile-8').get_text())
            self.assertNotIn('รอชื่อ', home.select_one('#people').get_text())
            self.assertNotIn('รอข้อมูลยืนยัน', home.select_one('#people').get_text())
            care = home.select_one('#care').get_text()
            for name in ['รักษารากฟัน', 'ครอบฟัน', 'ฟอกสีฟัน', 'ฟันปลอม', 'ขูดหินปูน', 'ศัลยกรรมช่องปาก']:
                self.assertIn(name, care)

    def test_preview_contact_matches_structured_data(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.build(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            home = BeautifulSoup((Path(directory) / 'index.html').read_text(encoding='utf-8'), 'html.parser')
            self.assertIn('16/5-6 หมู่ 2', home.get_text())
            self.assertIn('อนุธิดา ฝั้นสาย', home.select_one('#people').get_text())
            self.assertTrue(home.select('a[href="tel:+66616245053"]'))
            graph = json.loads(home.select_one('script[type="application/ld+json"]').string)['@graph']
            clinic = next(x for x in graph if x['@type'] == 'Dentist')
            self.assertEqual(clinic['telephone'], '+66616245053')
            self.assertNotIn('postalCode', clinic['address'])
            self.assertNotIn('aggregateRating', clinic)
            self.assertEqual(clinic['openingHoursSpecification'][0]['opens'], '12:00')
            self.assertEqual(clinic['openingHoursSpecification'][1]['dayOfWeek'], ['Saturday', 'Sunday'])

    def test_five_service_pages_are_reachable_and_drafts(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.build(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            services = json.loads((ROOT / 'content/services.json').read_text(encoding='utf-8'))['services']
            self.assertEqual(len(services), 5)
            for service in services:
                path = Path(directory) / 'services' / service['slug'] / 'index.html'
                self.assertTrue(path.exists(), path)
                page = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
                self.assertEqual(len(page.select('h1')), 1)
                self.assertIn('noindex', page.select_one('meta[name="robots"]')['content'])
                self.assertTrue(page.select('a[href="https://lin.ee/PQXEHQ5"]'))

    def test_legacy_redirects_and_preview_robots(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.build(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            target = Path(directory)
            self.assertIn('Disallow: /', (target / 'robots.txt').read_text())
            self.assertIn('/home / 301', (target / '_redirects').read_text(encoding='utf-8'))
            self.assertTrue((target / 'articles/index.html').exists())

    def test_production_requires_explicit_release_approval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            path = root / 'content/site.json'
            site = json.loads(path.read_text(encoding='utf-8'))
            site['release_approved'] = False
            path.write_text(json.dumps(site), encoding='utf-8')
            result = self.run_fixture(root, 'production')
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('release approval', result.stderr.lower())

    def test_verified_review_excerpts_replace_placeholders(self):
        with tempfile.TemporaryDirectory() as directory:
            result = self.build(directory)
            self.assertEqual(result.returncode, 0, result.stderr)
            home = BeautifulSoup((Path(directory) / 'index.html').read_text(encoding='utf-8'), 'html.parser')
            reviews = home.select_one('#reviews')
            self.assertEqual(len(reviews.select('blockquote')), 3)
            self.assertIn('คลินิกสะอาด คุณหมอใจดี', reviews.get_text())
            self.assertIn('ArtNapat ArtNapat', reviews.get_text())
            self.assertTrue(reviews.select('a[href="https://maps.app.goo.gl/ErVh54UezWfu4Br77"]'))
            self.assertEqual(reviews.select_one('time')['datetime'], '2026-12-08')
            self.assertNotIn('รอรีวิวจริง', reviews.get_text())
            self.assertNotIn('พื้นที่สำหรับ', reviews.get_text())

    def test_approved_release_excludes_unknown_doctors_and_review_placeholders(self):
        # Approval is a temporary fixture, never a change to real clinic content.
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            self.approve_fixture(root)
            site_path = root / 'content/site.json'
            site = json.loads(site_path.read_text(encoding='utf-8'))
            site['doctors'][-1]['confirmed'] = False
            site_path.write_text(json.dumps(site), encoding='utf-8')
            target = root / 'dist'
            result = self.run_fixture(root, 'production')
            self.assertEqual(result.returncode, 0, result.stderr)
            home = BeautifulSoup((target / 'index.html').read_text(encoding='utf-8'), 'html.parser')
            self.assertEqual(len(home.select('.doctor-card')), 7)
            self.assertFalse(home.select('#doctor-name-8,#doctor-profile-8'))
            self.assertFalse(home.select('.preview-bar,.pending-label'))
            self.assertEqual(len(home.select('#reviews blockquote')), 3)
            self.assertNotIn('พื้นที่สำหรับ', home.select_one('#reviews').get_text())
            self.assertEqual(home.select_one('meta[name="robots"]')['content'], 'index,follow')
            self.assertNotIn('Disallow: /', (target / 'robots.txt').read_text())

    def test_release_rejects_truthy_strings_in_each_approval_field(self):
        for filename, key in [('site.json', 'release_approved'), ('services.json', 'approved_for_publication'), ('editorial-drafts.json', 'approved_for_publication')]:
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as directory:
                root = self.fixture(directory)
                self.approve_fixture(root)
                path = root / 'content' / filename
                data = json.loads(path.read_text(encoding='utf-8'))
                data[key] = 'false'
                path.write_text(json.dumps(data), encoding='utf-8')
                result = self.run_fixture(root, 'production')
                self.assertNotEqual(result.returncode, 0, 'String approval must not publish')
                self.assertFalse((root / 'dist/index.html').exists())

    def test_release_rejects_invalid_calendar_date(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            self.approve_fixture(root)
            path = root / 'content/services.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            data['reviewed_on'] = '2026-99-99'
            path.write_text(json.dumps(data), encoding='utf-8')
            result = self.run_fixture(root, 'production')
            self.assertNotEqual(result.returncode, 0, 'Invalid review date must not publish')
            self.assertFalse((root / 'dist/index.html').exists())

    def test_article_output_cannot_escape_build_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            path = root / 'content/editorial-drafts.json'
            data = json.loads(path.read_text(encoding='utf-8'))
            unexpected = Path(directory) / 'unexpected'
            data['articles'][0]['slug'] = unexpected.as_posix()
            path.write_text(json.dumps(data), encoding='utf-8')
            result = self.run_fixture(root, 'preview')
            self.assertNotEqual(result.returncode, 0, 'Absolute article path must be rejected')
            self.assertFalse((unexpected / 'index.html').exists())


if __name__ == '__main__':
    unittest.main()
