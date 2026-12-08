"""Prepare an owner-approved public launch without unreviewed clinical drafts."""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


def prepare(output):
    site = json.loads((ROOT / 'content/site.json').read_text(encoding='utf-8'))
    if site.get('release_approved') is not True:
        raise ValueError('Public launch requires explicit owner release approval')
    output = Path(output).resolve()
    if output == ROOT or output in ROOT.parents or any(output.is_relative_to(ROOT / x) for x in ['content', 'templates', 'static', 'tools', 'tests', 'docs', 'qa', '.git', '.openai']):
        raise ValueError('Unsafe launch output directory')
    builder = runpy.run_path(str(ROOT / 'tools/build-site.py'))
    clinic = site['clinic']
    with tempfile.TemporaryDirectory(prefix='dentaneer-launch-') as directory:
        stage = Path(directory)
        builder['build'](stage, 'preview')
        path = stage / 'index.html'
        page = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
        for element in page.select('#articles,.article-dialog,.preview-bar,#notes,.section-draft-note,.service-detail-links,a[href="#articles"]'):
            element.decompose()
        for item in page.select('.faq-item'):
            if item['id'] not in {'faq-contact', 'faq-booking'}:
                item.decompose()
        page.select_one('.faq-intro > p').string = 'คำถามเกี่ยวกับการติดต่อคลินิกและการนัดหมาย'
        page.select_one('.faq-intro > .pending-label').decompose()
        for element in page.select('.answer-status'):
            element.decompose()
        for link in page.select('.service-card .card-pill'):
            link['href'] = clinic['line_url']
            link['target'] = '_blank'
            link['rel'] = ['noopener', 'noreferrer']
            link.string = 'สอบถามบริการนี้'
        # The public roster is sourced; any later unconfirmed placements stay private.
        for doctor in site['doctors']:
            if doctor['confirmed'] is not True:
                name = page.select_one('#doctor-name-' + doctor['id'])
                if name:
                    name.find_parent('article').decompose()
                dialog = page.select_one('#doctor-profile-' + doctor['id'])
                if dialog:
                    dialog.decompose()
        avatars = page.select_one('.avatars')
        avatars.clear()
        for card in page.select('.doctor-card'):
            avatars.append(page.new_tag('img', src=card.select_one('img')['src'], alt=''))
        page.select_one('meta[name="robots"]')['content'] = 'index,follow'
        path.write_text(str(page), encoding='utf-8')
        # These directories are generated inside this disposable stage, never source.
        for name in ['services', 'articles']:
            target = (stage / name).resolve()
            if not target.is_relative_to(stage.resolve()) or target == stage:
                raise ValueError('Unsafe generated draft directory')
            shutil.rmtree(target)
        # Preserve a useful destination for the old article URL without exposing drafts.
        article_dir = stage / 'articles'
        article_dir.mkdir()
        notice = builder['reader']('สาระน่ารู้', 'สาระน่ารู้จากเดนทาเนียร์', '<p>กำลังปรับปรุงเนื้อหาบทความ หากมีคำถามเรื่องการดูแลฟัน สามารถติดต่อคลินิกได้โดยตรง</p><p><a href="/#faq">ดูคำถามเรื่องการติดต่อและนัดหมาย</a></p>', clinic, '/')
        article_path = article_dir / 'index.html'
        article_path.write_text(notice, encoding='utf-8')
        for extra in [article_path, stage / '404.html']:
            html = BeautifulSoup(extra.read_text(encoding='utf-8'), 'html.parser')
            robots = html.select_one('meta[name="robots"]')
            if robots:
                robots['content'] = 'noindex,follow'
            else:
                html.head.append(html.new_tag('meta', attrs={'name': 'robots', 'content': 'noindex,follow'}))
            html.select_one('.reader-page-footer').string = clinic['name']
            extra.write_text(str(html), encoding='utf-8')
        (stage / 'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: ' + site['canonical_origin'] + '/sitemap.xml\n', encoding='utf-8')
        (stage / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>' + site['canonical_origin'] + '/</loc></url></urlset>', encoding='utf-8')
        header_path = stage / '_headers'
        header_path.write_text(header_path.read_text(encoding='utf-8').replace('  X-Robots-Tag: noindex, nofollow\n', ''), encoding='utf-8')
        (stage / '.build-manifest.json').unlink()
        files = [p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()]
        output.mkdir(parents=True, exist_ok=True)
        previous_path = output / '.build-manifest.json'
        previous = json.loads(previous_path.read_text(encoding='utf-8')) if previous_path.exists() else []
        for name in set(previous) - set(files):
            stale = (output / name).resolve()
            if stale.is_relative_to(output) and stale.is_file():
                stale.unlink()
        shutil.copytree(stage, output, dirs_exist_ok=True)
        previous_path.write_text(json.dumps(files), encoding='utf-8')
    print(f'Public launch prepared: {output}; clinical approval records unchanged')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    try:
        prepare(args.output)
    except (ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
