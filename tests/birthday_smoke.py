from pathlib import Path
import json, threading, http.server, functools
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
seed=json.loads((root/'site/data/birthdays.json').read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root/'cloudflare/public'))
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
from urllib.parse import urlparse,parse_qs
from collections import Counter
records=seed['records'].copy()
def api(route):
    u=urlparse(route.request.url);q=parse_qs(u.query)
    if u.path.endswith('/calendar'):
        c=Counter((r['month'],r['day']) for r in records)
        body=dict(schema=1,total=len(records),days=[dict(month=m,day=d,count=k,town=k) for (m,d),k in c.items()])
    elif route.request.method=='POST':
        v=route.request.post_data_json
        id=v['article_url'].split('/')[3]
        existing=next((r for r in records if r['id']==id),None)
        if existing and not v.get('replace'):
            route.fulfill(status=409,content_type='application/json',body=json.dumps(dict(error='confirm_replace',current=existing)))
            return
        if existing:
            existing.update(month=8,day=25,source='self',article_url=v['article_url'])
        else:
            records.append(dict(id=id,name=id,month=8,day=25,source='self',article_url=v['article_url']))
        body=dict(id=id,month=8,day=25,article_url=v['article_url'],manage_code='a'*64,replaced=bool(existing))
    else:
        rr=[r for r in records if r['month']==int(q.get('month',[8])[0]) and r['day']==int(q.get('day',[25])[0])]
        body=dict(schema=1,total=len(rr),records=rr,page=0)
    route.fulfill(status=200,content_type='application/json',body=json.dumps(body))
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in [320,390,1024]:
        page=browser.new_page(viewport={'width':width,'height':900})
        page.route('**/birthdays**',api)
        page.route('**/welcome-banner.webp',lambda route:route.fulfill(status=200,content_type='image/svg+xml',body='<svg xmlns="http://www.w3.org/2000/svg" width="1536" height="512"><rect width="1536" height="512" fill="#233b58"/></svg>'))
        page.goto(base+'/?month=8&day=25')
        page.wait_for_function("!document.getElementById('welcomeBanner').hidden")
        assert page.locator('#welcomeBanner').is_visible()
        assert '運命の人に出会えるかもね🌙' in page.locator('.welcome-message').inner_text()
        assert '登録できるのは1人1記事。' in page.locator('.registration-rules').inner_text()
        assert '出戻りの人は、戻った日の記事でもいいよ🌙' in page.locator('.registration-rules').inner_text()
        assert page.evaluate("(()=>{const r=document.getElementById('welcomeBanner').getBoundingClientRect();return Math.abs(r.width/r.height-3)<0.02})()")
        assert page.evaluate("document.getElementById('welcomeBanner').getBoundingClientRect().bottom <= document.querySelector('header').getBoundingClientRect().top")
        page.wait_for_function("document.getElementById('total').textContent==='44'")
        page.wait_for_function("document.querySelectorAll('#results .entry').length===3")
        assert page.locator('#results a').count()==6
        assert not page.locator('#registerButton').is_disabled()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#monthSelect').select_option('2')
        assert page.locator('#cal button').count()==29
        page.locator('#cal button').last.click()
        assert '2月29日' in page.locator('#resultTitle').inner_text()
        page.close()
    page=browser.new_page()
    page.route('**/birthdays**',api)
    page.goto(base+'/?month=8&day=25')
    page.wait_for_function("document.getElementById('total').textContent==='44'")
    assert 'noteデビューカレンダー' in page.title()
    assert page.locator('meta[property="og:image"]').get_attribute('content').endswith('/ogp-v2.png')
    assert page.locator('link[rel="manifest"]').get_attribute('href')=='/manifest.webmanifest'
    page.wait_for_function("document.querySelector('.app-logo').naturalWidth===192")
    page.wait_for_function("navigator.serviceWorker && navigator.serviceWorker.controller !== null")
    assert page.evaluate("(async()=>{const m=await (await fetch('/manifest.webmanifest')).json();return m.display==='standalone'&&m.icons.length===3})()")
    page.locator('#profile').fill('https://note.com/sample')
    page.locator('#consent').check()
    page.locator('#registerButton').click()
    page.wait_for_function("document.getElementById('registerMessage').textContent.includes('クリエイターページ')")
    assert len(records)==44
    page.locator('#profile').fill('https://note.com/sample/n/nabcdef123456')
    page.locator('#registerButton').click()
    page.wait_for_function("document.getElementById('manageCode').value.length===64")
    page.wait_for_function("document.getElementById('total').textContent==='45'")
    page.locator('#profile').fill('https://note.com/hono9556/n/nabcdef123457')
    page.once('dialog',lambda dialog:dialog.dismiss())
    page.locator('#registerButton').click()
    page.wait_for_function("document.getElementById('registerMessage').textContent.includes('キャンセル')")
    assert next(r for r in records if r['id']=='hono9556')['source']=='town'
    page.once('dialog',lambda dialog:dialog.accept())
    page.locator('#registerButton').click()
    page.wait_for_function("document.getElementById('registerMessage').textContent.includes('変更しました')")
    assert next(r for r in records if r['id']=='hono9556')['source']=='self'
    assert len(records)==45
    page.close()
    page=browser.new_page()
    page.route('**/birthdays**',lambda r:r.abort())
    page.goto(base+'/')
    page.wait_for_function("document.getElementById('status').textContent.includes('接続できません')")
    assert page.locator('#registerButton').is_disabled()
    assert page.locator('#total').inner_text()=='—'
    print('BROWSER PASS: same-origin API, 320/390/1024, 44 town mock, leap day, registration, DB outage fail closed')
    browser.close()
server.shutdown()
