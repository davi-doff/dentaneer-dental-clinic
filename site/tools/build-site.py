"""Build the approved design and editable drafts; never publish or change DNS."""
import argparse
from datetime import date
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit
from xml.sax.saxutils import escape as xml_escape

from bs4 import BeautifulSoup
from content_validation import validate_editorial, validate_slug
from render_reviews import render_reviews

ROOT = Path(__file__).resolve().parents[1]
esc = escape


def load(name):
    return json.loads((ROOT / 'content' / name).read_text(encoding='utf-8'))


def fragment(html):
    return BeautifulSoup(html, 'html.parser')


def telephone(clinic):
    digits = re.sub(r'\D', '', clinic['phone'])
    if not re.fullmatch(r'0\d{8,9}', digits):
        raise ValueError('phone must be a Thai domestic number')
    return '+66' + digits[1:]


def validate(site, services, editorial):
    for content, key in [(site, 'release_approved'), (services, 'approved_for_publication'), (editorial, 'approved_for_publication')]:
        if not isinstance(content[key], bool):
            raise ValueError('Release approval flags must be JSON booleans')
    validate_editorial(editorial)
    if site['canonical_origin'] != 'https://www.dentaneerclinic.com':
        raise ValueError('canonical_origin must match the approved domain')
    c = site['clinic']
    telephone(c)
    for key, hosts in [('line_url', {'lin.ee', 'line.me'}), ('facebook_url', {'www.facebook.com', 'facebook.com'}), ('maps_url', {'maps.app.goo.gl', 'www.google.com', 'maps.google.com'})]:
        u = urlsplit(c[key])
        if u.scheme != 'https' or u.hostname not in hosts or u.username or u.password:
            raise ValueError(f'Invalid {key}')
    for key in ('weekday_hours', 'weekend_hours'):
        hours = c[key]
        if len(hours) != 2 or any(not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', x) for x in hours) or hours[0] >= hours[1]:
            raise ValueError(f'Invalid {key}')
    doctor_ids = set()
    for doctor in site['doctors']:
        if type(doctor['confirmed']) is not bool or doctor['id'] in doctor_ids:
            raise ValueError('Invalid or duplicate doctor record')
        doctor_ids.add(doctor['id'])
        if doctor['confirmed']:
            if not all(isinstance(doctor.get(k), str) and doctor[k].strip() for k in ['name', 'prefix', 'qualification', 'english_name']):
                raise ValueError('Confirmed doctor identity is incomplete')
            image = (ROOT / 'static' / doctor['image']).resolve()
            if not image.is_relative_to(ROOT / 'static/assets') or not image.is_file():
                raise ValueError('Doctor portrait must reference a bundled asset')
            if not doctor.get('care') or any(not isinstance(item, str) or not item.strip() for item in doctor['care']):
                raise ValueError('Confirmed doctor care fields are required')
    if len(services['services']) != 5:
        raise ValueError('Expected five service drafts')
    service_slugs = set()
    for s in services['services']:
        validate_slug(s['slug'])
        if s['slug'] in service_slugs:
            raise ValueError('Duplicate service slug')
        service_slugs.add(s['slug'])
        for source in s['sources']:
            if not source['url'].startswith('https://'):
                raise ValueError('References must use HTTPS')


def contacts(c):
    return f'<div class="editorial-contact-links"><a href="{esc(c["line_url"])}" target="_blank" rel="noopener noreferrer">เพิ่มเพื่อน LINE {esc(c["line_id"])}</a><a href="tel:{telephone(c)}">โทร {esc(c["phone"])}</a><a href="{esc(c["facebook_url"])}" target="_blank" rel="noopener noreferrer">Facebook</a></div>'


def reader(title, description, body, c, back='/#care'):
    return f'''<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{esc(description)}"><title>{esc(title)} | เดนทาเนียร์</title><link rel="stylesheet" href="/styles.css"><link rel="icon" href="/assets/source-01.jpg"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;500;600;700;800&amp;family=Manrope:wght@400;500;600;700;800&amp;display=swap" rel="stylesheet"></head><body class="editorial-page"><header class="reader-page-header"><a class="brand" href="/"><img src="/assets/source-01.jpg" width="36" height="36" alt=""><span>DENTANEER<small>DENTAL CLINIC</small></span></a><a class="reader-back" href="{esc(back)}">กลับหน้าหลัก</a></header><main class="editorial-page-main"><h1>{esc(title)}</h1>{body}<section class="editorial-page-contact"><h2>ติดต่อเดนทาเนียร์</h2>{contacts(c)}</section></main><footer class="reader-page-footer">เว็บไซต์ฉบับตรวจทาน · ยังไม่ได้ย้ายจากเว็บเดิม</footer></body></html>'''


def structured_data(site):
    c = site['clinic']
    origin = site['canonical_origin']
    clinic_id = origin + '/#clinic-entity'
    graph = [{
        '@type': 'Dentist', '@id': clinic_id, 'name': c['name'], 'url': origin + '/',
        'telephone': telephone(c), 'image': origin + '/assets/clinic-gallery-01.jpg',
        'logo': origin + '/assets/source-01.jpg', 'hasMap': c['maps_url'],
        'sameAs': [c['facebook_url'], c['line_url']],
        'address': {'@type': 'PostalAddress', 'streetAddress': c['street_address'], 'addressLocality': c['locality'], 'addressRegion': c['region'], 'addressCountry': 'TH'},
        'openingHoursSpecification': [
            {'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], 'opens': c['weekday_hours'][0], 'closes': c['weekday_hours'][1]},
            {'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Saturday', 'Sunday'], 'opens': c['weekend_hours'][0], 'closes': c['weekend_hours'][1]}
        ]
    }]
    for d in site['doctors']:
        if d['confirmed']:
            graph.append({'@type': 'Person', '@id': origin + '/#dentist-' + d['id'], 'name': d['name'], 'worksFor': {'@id': clinic_id}, 'hasCredential': {'@type': 'EducationalOccupationalCredential', 'name': d['qualification']}})
    return {'@context': 'https://schema.org', '@graph': graph}


def render_home(stage, site, services, reviews, mode):
    c = site['clinic']
    page = BeautifulSoup((stage / 'index.html').read_text(encoding='utf-8'), 'html.parser')
    page.title.string = c['name'] + ' สันกำแพง เชียงใหม่'
    page.select_one('meta[name="description"]')['content'] = f'{c["name"]} ต้นเปา สันกำแพง เชียงใหม่ เปิดทุกวัน ติดต่อ LINE {c["line_id"]} หรือโทร {c["phone"]}'
    for doctor in site['doctors']:
        ident = doctor['id']
        name = page.select_one('#doctor-name-' + ident)
        dialog = page.select_one('#doctor-profile-' + ident)
        if not name or not dialog:
            raise ValueError('Unknown doctor placement')
        if not doctor['confirmed']:
            if mode == 'production':
                name.find_parent('article').decompose()
                dialog.decompose()
            continue
        full_name = doctor['prefix'] + ' ' + doctor['name']
        english_name = 'Dr. ' + doctor['english_name']
        name.string = full_name
        card = name.find_parent('article')
        card.select_one('.doctor-placeholder').string = english_name
        card.select_one('.doctor-placeholder')['class'] = ['doctor-english-name']
        card.select('.doctor-bio dd')[0].string = doctor['qualification']
        card.select('.doctor-bio dd')[1].string = ' · '.join(doctor['care'])
        card.select_one('img')['src'] = doctor['image']
        card.select_one('img')['alt'] = doctor['name']
        dialog.select_one('h2').string = full_name
        dialog.select_one('.pending-label').string = english_name
        dialog.select_one('.pending-label')['class'] = ['doctor-english-name']
        dialog.select_one('img')['src'] = doctor['image']
        dialog.select_one('img')['alt'] = doctor['name']
        values = dialog.select('.doctor-profile-fields dd')
        values[0].string = full_name
        values[1].string = doctor['qualification']
        values[2].clear()
        values[2].append(fragment('<ul class="doctor-care-list">' + ''.join('<li>' + esc(item) + '</li>' for item in doctor['care']) + '</ul>'))
        values[3].find_previous_sibling('dt').string = 'วันออกตรวจ'
        values[3].string = doctor.get('schedule') or 'สอบถามวันออกตรวจกับคลินิกก่อนนัดหมาย'
        dialog.select_one('.draft-note').string = 'ติดต่อคลินิกผ่าน LINE หรือโทรศัพท์ เพื่อสอบถามวันออกตรวจและนัดหมายกับคุณหมอท่านนี้'
    details = f'''<div class="clinic-contact-details"><div><h3>แวะมาหาเรา</h3><address>{esc(c['name'])}<br>{esc(c['address'])}</address><a class="map-link" href="{esc(c['maps_url'])}" target="_blank" rel="noopener noreferrer">เปิดเส้นทางใน Google Maps ↗</a></div><div><h3>เปิดทุกวัน</h3><dl class="opening-hours"><div><dt>จันทร์–ศุกร์</dt><dd>{'–'.join(c['weekday_hours'])} น.</dd></div><div><dt>เสาร์–อาทิตย์</dt><dd>{'–'.join(c['weekend_hours'])} น.</dd></div></dl><a class="contact-phone" href="tel:{telephone(c)}">{esc(c['phone'])}</a><p class="contact-small">ติดต่อคลินิกเพื่อสอบถามวันและเวลานัดหมาย</p></div></div>'''
    page.select_one('#contact .contact-channels').insert_before(fragment(details))
    page.select_one('.contact-line-id').string = 'LINE ID: ' + c['line_id']
    page.select_one('.mobile-contact').append(fragment(f'<a class="mobile-contact-link mobile-phone" href="tel:{telephone(c)}"><span aria-hidden="true">☎</span><span>โทรคลินิก</span></a>'))
    links = '<nav class="service-detail-links" aria-label="ข้อมูลบริการฉบับร่าง"><p>ทำความรู้จักแต่ละเรื่องก่อนปรึกษาคุณหมอ</p>' + ''.join(f'<a href="/services/{s["slug"]}/">{esc(s["title"])} <span aria-hidden="true">↗</span></a>' for s in services['services']) + '</nav>'
    page.select_one('#care').append(fragment(links))
    availability = services['clinic_availability']
    other_services = '<div class="additional-services"><h3>บริการทันตกรรมอื่น ๆ</h3><ul>' + ''.join('<li>' + esc(item) + '</li>' for item in availability['additional_services']) + f'</ul><p>สอบถามรายละเอียดและนัดหมายผ่าน <a href="{esc(c["line_url"])}" target="_blank" rel="noopener noreferrer">LINE {esc(c["line_id"])}</a></p></div>'
    page.select_one('#care').append(fragment(other_services))
    page.select_one('#articles').append(fragment('<p class="article-hub-link"><a class="text-link" href="/articles/">ดูบทความทั้งหมด ↗</a></p>'))
    page.select_one('.team-note').string = 'กรุณาสอบถามตารางออกตรวจล่าสุดกับคลินิกก่อนนัดหมาย'
    render_reviews(page, reviews)
    if mode == 'production':
        for element in page.select('.preview-bar,#notes,.section-draft-note'):
            element.decompose()
        avatars = page.select_one('.avatars')
        avatars.clear()
        for card in page.select('.doctor-card'):
            avatars.append(page.new_tag('img', src=card.select_one('img')['src'], alt=''))
    node = page.new_tag('script', type='application/ld+json')
    node.string = json.dumps(structured_data(site), ensure_ascii=False).replace('<', '\\u003c')
    page.head.append(node)
    (stage / 'index.html').write_text(str(page), encoding='utf-8')


def build(output, mode='preview'):
    site, services, editorial = load('site.json'), load('services.json'), load('editorial-drafts.json')
    reviews = load('reviews.json')
    validate(site, services, editorial)
    if mode == 'production':
        # A checked-in boolean is an explicit release gate; the editor cannot change it.
        if site['release_approved'] is not True:
            raise ValueError('Production requires explicit owner release approval')
        if services['approved_for_publication'] is not True or editorial['approved_for_publication'] is not True:
            raise ValueError('Production requires clinical and owner approval for medical content')
        for content in [services, editorial]:
            reviewer, reviewed_on = content.get('reviewed_by'), content.get('reviewed_on')
            if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(reviewed_on, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', reviewed_on):
                raise ValueError('Production requires an identified clinical reviewer and review date')
            try:
                date.fromisoformat(reviewed_on)
            except ValueError as error:
                raise ValueError('Clinical review date must be a valid calendar date') from error
    output = Path(output).resolve()
    if output == ROOT or output in ROOT.parents or any(output.is_relative_to(ROOT / x) for x in ['content', 'templates', 'static', 'tools', 'tests', 'qa', 'docs']):
        raise ValueError('Unsafe output directory')
    c = site['clinic']
    with tempfile.TemporaryDirectory(prefix='dentaneer-build-') as temp:
        stage = Path(temp)
        shutil.copytree(ROOT / 'static', stage, dirs_exist_ok=True)
        shutil.copyfile(ROOT / 'templates/index.html', stage / 'index.html')
        env = dict(os.environ, DENTANEER_BUILD_OUTPUT=str(stage), PYTHONIOENCODING='utf-8')
        subprocess.run([sys.executable, str(ROOT / 'tools/render-editorial.py')], env=env, check=True, capture_output=True)
        render_home(stage, site, services, reviews, mode)
        for service in services['services']:
            body = '<span class="pending-label">ฉบับร่าง · รอทันตแพทย์ตรวจทาน</span><p class="editorial-lead">' + esc(service['lead']) + '</p>'
            for section in service['sections']:
                body += '<section class="editorial-section"><h2>' + esc(section['heading']) + '</h2>' + ''.join('<p>' + esc(p) + '</p>' for p in section['paragraphs']) + '</section>'
            note = 'คลินิกระบุว่ามีบริการนี้ในเว็บไซต์ปัจจุบัน เนื้อหาความรู้หน้านี้ยังรอทันตแพทย์ตรวจทาน กรุณาสอบถามแนวทางการรักษา ค่าใช้จ่าย และวันนัดกับคลินิก' if mode == 'preview' else 'ข้อมูลทั่วไปไม่แทนการตรวจประเมินรายบุคคล กรุณาสอบถามรายละเอียดและนัดหมายกับคลินิก'
            body += '<aside class="editorial-takeaway"><p>' + note + '</p></aside><div class="editorial-citations">อ้างอิง: ' + ' · '.join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])}</a>' for s in service['sources']) + '</div>'
            path = stage / 'services' / service['slug'] / 'index.html'
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(reader(service['title'], service['description'], body, c), encoding='utf-8')
        hub = '<span class="pending-label">บทความฉบับร่าง · รอทันตแพทย์ตรวจทาน</span><div class="article-hub-list">' + ''.join(f'<a href="/articles/{esc(a["slug"])}/"><h2>{esc(a["title"])}</h2><p>{esc(a["summary"])}</p><span>อ่านบทความ ↗</span></a>' for a in editorial['articles']) + '</div>'
        (stage / 'articles/index.html').write_text(reader('บทความดูแลรอยยิ้ม', 'ความรู้ดูแลสุขภาพช่องปากจากเดนทาเนียร์ พร้อมแหล่งอ้างอิงสำหรับตรวจทาน', hub, c, '/#articles'), encoding='utf-8')
        (stage / '404.html').write_text(reader('ไม่พบหน้านี้', 'ไม่พบหน้าที่ต้องการ', '<p>ลิงก์อาจเปลี่ยนไปแล้ว <a href="/">กลับหน้าหลัก</a> เพื่อเลือกหัวข้อที่ต้องการ</p>', c, '/'), encoding='utf-8')
        urls = []
        for path in stage.rglob('*.html'):
            relative = path.relative_to(stage).as_posix()
            route = '/' + relative.removesuffix('index.html') if relative != '404.html' else '/404.html'
            page = BeautifulSoup(path.read_text(encoding='utf-8'), 'html.parser')
            if mode == 'production':
                for element in page.select('.pending-label,.editorial-review-notes,.article-note'):
                    element.decompose()
                for element in page.select('.article-meta>span'):
                    element.string = 'ความรู้ดูแลช่องปาก'
                for element in page.select('.editorial-health-note'):
                    element.string = 'เนื้อหาความรู้ทั่วไป ไม่แทนการตรวจประเมินเฉพาะบุคคล'
                for element in page.select('.answer-status'):
                    if 'ร่างคำตอบ' in element.get_text():
                        element.string = 'ความรู้ดูแลช่องปากทั่วไป'
                for element in page.select('.reader-page-footer'):
                    element.string = c['name']
                page.title.string = page.title.get_text().replace(' ฉบับร่าง', '')
            for old in page.select('meta[name="robots"],link[rel="canonical"],meta[property^="og:"],meta[name="twitter:card"]'):
                old.decompose()
            robots = page.new_tag('meta', attrs={'name': 'robots', 'content': 'noindex,nofollow' if mode == 'preview' or relative == '404.html' else 'index,follow'})
            page.head.append(robots)
            canonical = site['canonical_origin'] + route
            page.head.append(page.new_tag('link', rel='canonical', href=canonical))
            description = page.select_one('meta[name="description"]')['content']
            for prop, value in [('og:type', 'website'), ('og:locale', 'th_TH'), ('og:title', page.title.get_text()), ('og:description', description), ('og:url', canonical), ('og:image', site['canonical_origin'] + '/assets/clinic-gallery-01.jpg')]:
                page.head.append(page.new_tag('meta', attrs={'property': prop, 'content': value}))
            page.head.append(page.new_tag('meta', attrs={'name': 'twitter:card', 'content': 'summary_large_image'}))
            for a in page.select('a[href]'):
                replacements = {'https://lin.ee/PQXEHQ5': c['line_url'], 'https://www.facebook.com/DentaneerDC': c['facebook_url']}
                if a['href'] in replacements:
                    a['href'] = replacements[a['href']]
            path.write_text(str(page), encoding='utf-8')
            if relative != '404.html':
                urls.append(canonical)
        (stage / 'robots.txt').write_text('User-agent: *\n' + ('Disallow: /\n' if mode == 'preview' else 'Allow: /\nSitemap: ' + site['canonical_origin'] + '/sitemap.xml\n'), encoding='utf-8')
        sitemap = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join('<url><loc>' + xml_escape(url) + '</loc></url>' for url in sorted(urls)) + '</urlset>'
        (stage / 'sitemap.xml').write_text(sitemap, encoding='utf-8')
        (stage / '_redirects').write_text('/home / 301\n/home/ / 301\n/สาระนาร /articles/ 301\n/สาระนาร/ /articles/ 301\n', encoding='utf-8')
        (stage / '_headers').write_text('/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n' + ('  X-Robots-Tag: noindex, nofollow\n' if mode == 'preview' else ''), encoding='utf-8')
        # Delete only stale files previously generated by this builder, never user files.
        output.mkdir(parents=True, exist_ok=True)
        manifest_path = output / '.build-manifest.json'
        previous = json.loads(manifest_path.read_text()) if manifest_path.exists() else []
        manifest = [p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file()]
        for name in set(previous) - set(manifest):
            stale = (output / name).resolve()
            if stale.is_relative_to(output) and stale.is_file():
                stale.unlink()
        shutil.copytree(stage, output, dirs_exist_ok=True)
        manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
    print(f'Built {mode} site: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--mode', choices=['preview', 'production'], default='preview')
    args = parser.parse_args()
    try:
        build(args.output, args.mode)
    except (ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
