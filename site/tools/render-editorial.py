"""Render reviewable editorial drafts into the local website (no publication)."""
from pathlib import Path
from html import escape
import json
import os
from bs4 import BeautifulSoup
from content_validation import validate_editorial

ROOT = Path(__file__).resolve().parents[1]
DIST = Path(os.environ.get('DENTANEER_BUILD_OUTPUT', ROOT / 'dist'))
DATA = json.loads((ROOT / 'content/editorial-drafts.json').read_text(encoding='utf-8'))
validate_editorial(DATA)
# Preview remains reviewable even when a later release has been approved.
SOURCES = DATA['sources']
esc = escape


def reference_links(keys):
    links = []
    for key in dict.fromkeys(keys):
        ref = SOURCES[key]
        assert ref['url'].startswith('https://')
        links.append(f'<a href="{esc(ref["url"])}" target="_blank" rel="noopener noreferrer">{esc(ref["label"])}</a>')
    return '<div class="editorial-citations"><span>อ้างอิง:</span> ' + ' · '.join(links) + '</div>' if links else ''


def contact_links():
    return '<div class="editorial-contact-links"><a href="https://lin.ee/PQXEHQ5" target="_blank" rel="noopener noreferrer">เพิ่มเพื่อน LINE @dentaneer</a><a href="https://www.facebook.com/DentaneerDC" target="_blank" rel="noopener noreferrer">เปิด Facebook</a></div>'


def article_body(article):
    body = f'<p class="editorial-lead">{esc(article["lead"])}</p>'
    for section in article['sections']:
        body += '<section class="editorial-section"><h3>' + esc(section['heading']) + '</h3>'
        body += ''.join('<p>' + esc(p) + '</p>' for p in section['paragraphs'])
        body += reference_links(section['sources']) + '</section>'
    body += f'<aside class="editorial-takeaway"><strong>จำไว้ใช้ในทุกวัน</strong><p>{esc(article["takeaway"])}</p></aside>'
    body += '<p class="editorial-health-note">เนื้อหาความรู้ทั่วไป ไม่แทนการตรวจประเมินเฉพาะบุคคล ฉบับนี้ยังรอทันตแพทย์ตรวจทานและเจ้าของอนุมัติก่อนเผยแพร่</p>'
    return body


def source_log(article):
    return '<details class="editorial-review-notes"><summary>หมายเหตุสำหรับตรวจทานร่าง</summary><p>ตรวจแหล่งอ้างอิงวันที่ 27 พฤศจิกายน 2569 ยังไม่มีผู้ตรวจทานทางคลินิกหรือวันที่เผยแพร่</p><ul>' + ''.join('<li>' + esc(p) + '</li>' for p in article['review_points']) + '</ul></details>'


path = DIST / 'index.html'
page = BeautifulSoup(path.read_text(encoding='utf-8-sig'), 'html.parser')
cards = page.select('.article-card')
assert len(cards) == 3
for card, article in zip(cards, DATA['articles']):
    button = card.select_one('.article-open')
    button['aria-label'] = 'อ่านร่างบทความ ' + article['title']
    card.select_one('.article-category').string = article['category']
    title = card.select_one('.article-copy h3')
    title.clear()
    for i, line in enumerate(article['card_title']):
        if i:
            title.append(page.new_tag('br'))
        title.append(line)
    card.select_one('.article-copy > p').string = article['summary']
    card.select_one('.article-meta > span').string = 'ร่าง · รอคุณหมอตรวจ'
    card.select_one('.read-label').string = 'อ่านบทความ'
    card.select_one('.art-label').string = article['english_label']
    card.select_one('.art-decoration').string = article['art_word']
    ident = article['id']
    url = '/articles/' + article['slug'] + '/'
    dialog = f'''<dialog id="{ident}" class="article-dialog" aria-labelledby="{ident}-title"><div class="article-dialog-toolbar"><span class="overline">DENTANEER JOURNAL</span><button class="dialog-close" aria-label="ปิดบทความ">×</button></div><div class="article-reader"><span class="pending-label">ฉบับร่าง · รอทันตแพทย์ตรวจทาน</span><h2 id="{ident}-title">{esc(article['title'])}</h2>{article_body(article)}<a class="button secondary article-fullpage" href="{url}">เปิดอ่านแบบเต็มหน้า</a>{source_log(article)}</div></dialog>'''
    old = page.find('dialog', id=ident)
    assert old is not None
    old.replace_with(BeautifulSoup(dialog, 'html.parser').dialog)
    other_links = ''.join(f'<a href="/articles/{esc(a["slug"])}/">{esc(a["title"])}</a>' for a in DATA['articles'] if a['id'] != ident)
    fullpage = f'''<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><meta name="description" content="{esc(article['seo_description'])}"><title>{esc(article['title'])} | Dentaneer ฉบับร่าง</title><link rel="icon" href="/assets/source-01.jpg"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;500;600;700;800&amp;family=Manrope:wght@400;500;600;700;800&amp;display=swap" rel="stylesheet"><link rel="stylesheet" href="/styles.css"></head><body class="editorial-page"><header class="reader-page-header"><a class="brand" href="/#articles"><img src="/assets/source-01.jpg" alt="" width="36" height="36"><span>DENTANEER<small>DENTAL CLINIC</small></span></a><a class="reader-back" href="/#articles">กลับไปหน้าบทความ</a></header><main class="editorial-page-main"><article><span class="overline">DENTANEER JOURNAL</span><span class="pending-label">ฉบับร่าง · รอทันตแพทย์ตรวจทาน</span><h1>{esc(article['title'])}</h1>{article_body(article)}{source_log(article)}</article><nav class="editorial-related" aria-label="บทความอื่น"><h2>อ่านเรื่องอื่นต่อ</h2>{other_links}</nav><section class="editorial-page-contact"><h2>ติดต่อเดนทาเนียร์</h2>{contact_links()}<a class="reader-back" href="/#faq">ดูคำถามที่พบบ่อย</a></section></main><div class="reader-page-footer">ร่างเนื้อหาสำหรับตรวจทาน · ยังไม่ได้เผยแพร่เว็บไซต์จริง</div></body></html>'''
    output = (DIST / 'articles' / article['slug'] / 'index.html').resolve()
    if not output.is_relative_to(DIST.resolve()):
        raise ValueError('Article output must stay inside the build directory')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(fullpage, encoding='utf-8')

page.select_one('.article-note').string = 'บทความฉบับเต็มสำหรับตรวจทาน · มีแหล่งอ้างอิง · รอทันตแพทย์ตรวจและเจ้าของอนุมัติก่อนเผยแพร่'
intro = page.select_one('#faq .faq-intro > p')
intro.string = 'รวมคำถามเรื่องการติดต่อเดนทาเนียร์ และความรู้ดูแลฟันเบื้องต้น'
page.select_one('#faq .faq-intro > .pending-label').string = '10 คำตอบ · เนื้อหาสุขภาพรอคุณหมอตรวจ'
faq = page.select_one('.faq-list')
faq.clear()
for item in DATA['faq']:
    status = 'ช่องทางที่เจ้าของยืนยันแล้ว' if item['status'] == 'owner_confirmed_contact' else 'การทำงานของลิงก์บนเว็บไซต์' if item['status'] == 'verified_site_behavior' else 'ร่างคำตอบ · รอทันตแพทย์ตรวจทาน'
    html = f'''<details class="faq-item" id="faq-{esc(item['id'])}"><summary>{esc(item['question'])}<span class="faq-icon" aria-hidden="true"></span></summary><div class="faq-answer"><span class="answer-status">{status}</span><p>{esc(item['answer'])}</p>{reference_links(item['sources'])}{contact_links() if item.get('show_contact_links') else ''}</div></details>'''
    faq.append(BeautifulSoup(html, 'html.parser').details)

notes = page.select_one('#notes')
if notes:
    for paragraph in notes.find_all('p'):
        if 'โครงบทความ' in paragraph.get_text():
            paragraph.string = 'เพิ่มบทความฉบับเต็ม 3 เรื่องและ FAQ 10 ข้อพร้อมแหล่งอ้างอิงแล้ว เนื้อหาสุขภาพยังรอทันตแพทย์ตรวจและเจ้าของอนุมัติ ลิงก์ LINE และ Facebook เป็นช่องทางที่เจ้าของยืนยันแล้ว หน้านี้ยังปิดการทำดัชนีค้นหา'
path.write_text(str(page), encoding='utf-8')
print('Rendered article drafts and FAQ into the selected preview output.')
