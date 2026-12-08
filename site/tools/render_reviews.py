"""Render short, attributed excerpts verified on the clinic's public listing."""
from datetime import date
from html import escape
from urllib.parse import urlsplit

from bs4 import BeautifulSoup


def render_reviews(page, data):
    if data.get('verified_from_primary_source') is not True:
        raise ValueError('Reviews require primary-source verification')
    url = urlsplit(data['source_url'])
    if url.scheme != 'https' or url.hostname not in {'maps.app.goo.gl', 'www.google.com'} or url.username or url.password:
        raise ValueError('Invalid Google Maps review source')
    checked = date.fromisoformat(data['verified_on'])
    if not isinstance(data['rating'], (int, float)) or not 0 <= data['rating'] <= 5:
        raise ValueError('Invalid review rating')
    if not isinstance(data['review_count'], int) or data['review_count'] < len(data['reviews']):
        raise ValueError('Invalid review count')
    source_url = escape(data['source_url'], quote=True)
    month = ['มกราคม', 'กุมภาพันธ์', 'มีนาคม', 'เมษายน', 'พฤษภาคม', 'มิถุนายน', 'กรกฎาคม', 'สิงหาคม', 'กันยายน', 'ตุลาคม', 'พฤศจิกายน', 'ธันวาคม'][checked.month - 1]
    checked_text = f'{checked.day} {month} {checked.year + 543}'
    section = page.select_one('#reviews')
    section.select_one('.section-heading > p').clear()
    section.select_one('.section-heading > p').append('คัดความคิดเห็นบางส่วนจาก Google Maps ของคลินิก พร้อมแหล่งที่มา')
    section.select_one('.review-intro p').string = 'ความคิดเห็นจากผู้รีวิวบน Google Maps ของเดนทาเนียร์'
    rating = BeautifulSoup(f'<div class="review-rating-snapshot"><div><span aria-hidden="true">★</span> <strong>{data["rating"]:g}</strong><span class="review-rating-scale">/ 5</span></div><p>จาก {data["review_count"]} รีวิวบน Google Maps</p></div>', 'html.parser')
    section.select_one('.review-intro-footer').insert_before(rating)
    section.select_one('.review-intro-footer').replace_with(BeautifulSoup(f'<div class="review-snapshot-date">ตรวจข้อมูล <time datetime="{checked.isoformat()}">{checked_text}</time></div>', 'html.parser'))
    board = section.select_one('.review-board')
    board.clear()
    board.append(BeautifulSoup('<div class="review-board-heading"><span>รีวิวจาก Google Maps</span><span class="review-source-label">คัดข้อความบางส่วน</span></div>', 'html.parser'))
    for item in data['reviews']:
        if not all(isinstance(item.get(key), str) and item[key].strip() for key in ['author', 'excerpt']):
            raise ValueError('Review author and excerpt are required')
        if type(item['rating']) is not int or not 1 <= item['rating'] <= 5:
            raise ValueError('Invalid individual review rating')
        html = f'''<div class="review-slot real-review"><span class="quote-mark" aria-hidden="true">“</span><figure><blockquote><p>{escape(item['excerpt'])}</p></blockquote><figcaption><strong>{escape(item['author'])}</strong><span class="review-person-rating">{item['rating']}/5 · Google Maps</span><a href="{source_url}" target="_blank" rel="noopener noreferrer">ดูรีวิวบน Google Maps ↗</a></figcaption></figure></div>'''
        board.append(BeautifulSoup(html, 'html.parser'))
    board.append(BeautifulSoup(f'<div class="review-board-footer"><p>แสดงข้อความคัดบางส่วนจากรีวิวสาธารณะ คะแนนและจำนวนรีวิวเป็นข้อมูล ณ วันที่ระบุ</p><a class="text-link" href="{source_url}" target="_blank" rel="noopener noreferrer">ดูรีวิวทั้งหมดบน Google Maps ↗</a></div>', 'html.parser'))
