from pathlib import Path
import json, threading, http.server, functools
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
seed=json.loads((root/'site/data/birthdays.json').read_text())
handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root/'site'))
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in [320,390,1024]:
        page=browser.new_page(viewport={'width':width,'height':900})
        page.route('https://royal-origin-api.nero-prince.workers.dev/**',lambda r:r.abort())
        page.goto(f'http://127.0.0.1:{server.server_port}/?month=8&day=25')
        page.wait_for_function("document.getElementById('total').textContent==='44'")
        page.wait_for_function("document.querySelectorAll('#results .entry').length===3")
        assert page.locator('#registerButton').is_disabled()
        assert page.locator('#results a').count()==6
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.locator('#monthSelect').select_option('2')
        assert page.locator('#cal button').count()==29
        page.locator('#cal button').last.click()
        assert '2月29日' in page.locator('#resultTitle').inner_text()
        page.close()
    page=browser.new_page()
    records=seed['records']+[dict(id='sample',name='sample',month=8,day=25,source='self',article_url='https://note.com/sample/n/nabcdef123456')]
    def api(route):
        from urllib.parse import urlparse,parse_qs
        u=urlparse(route.request.url);q=parse_qs(u.query)
        if u.path.endswith('/calendar'):
            from collections import Counter
            c=Counter((r['month'],r['day']) for r in records)
            body=dict(schema=1,total=len(records),days=[dict(month=m,day=d,count=k,town=0) for (m,d),k in c.items()])
        elif route.request.method=='POST':
            body=dict(id='sample',month=8,day=25,article_url='https://note.com/sample/n/nabcdef123456',manage_code='a'*64)
        else:
            rr=[r for r in records if r['month']==int(q.get('month',[8])[0]) and r['day']==int(q.get('day',[25])[0])]
            body=dict(schema=1,total=len(rr),records=rr,page=0)
        route.fulfill(status=200,content_type='application/json',headers={'Access-Control-Allow-Origin':'*'},body=json.dumps(body))
    page.route('https://royal-origin-api.nero-prince.workers.dev/**',api)
    page.goto(f'http://127.0.0.1:{server.server_port}/?month=8&day=25')
    page.wait_for_function("document.getElementById('total').textContent==='45'")
    page.wait_for_function("document.querySelectorAll('#results .entry').length===4")
    assert not page.locator('#registerButton').is_disabled()
    page.locator('#profile').fill('https://note.com/sample/n/nabcdef123456')
    page.locator('#consent').check()
    page.locator('#registerButton').click()
    page.wait_for_function("document.getElementById('manageCode').value.length===64")
    print('BROWSER PASS: 320/390/1024, 44 town fallback, leap day, live mock registration')
    browser.close()
server.shutdown()
