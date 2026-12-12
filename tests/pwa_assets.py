from pathlib import Path
import json,struct
from html.parser import HTMLParser
root=Path(__file__).resolve().parents[1]/'cloudflare/public'
class Head(HTMLParser):
    def __init__(self):super().__init__();self.meta={};self.links={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta' and 'content' in a:self.meta[a.get('property') or a.get('name')]=a['content']
        if tag=='link':self.links[a.get('rel')]=a.get('href')
h=Head();h.feed((root/'index.html').read_text())
assert h.meta['og:title']=='noteデビューカレンダー🌙｜記念日で、繋がろう。'
assert h.meta['og:url']=='https://royal-origin-api.nero-prince.workers.dev/'
assert h.meta['og:image']==h.meta['og:url']+'ogp-v2.png'
assert h.meta['og:image:type']=='image/png'
assert h.links['manifest']=='/manifest.webmanifest'
assert h.links['apple-touch-icon']=='/apple-touch-icon-v2.png'
manifest=json.loads((root/'manifest.webmanifest').read_text())
assert manifest['start_url']==manifest['scope']==manifest['id']=='/'
assert manifest['display']=='standalone'
assert manifest['name']=='noteデビューカレンダー🌙'
assert {(i['sizes'],i['purpose']) for i in manifest['icons']}=={('192x192','any'),('512x512','any'),('512x512','maskable')}
for name,w,h in [('icon-192-v2.png',192,192),('icon-512-v2.png',512,512),('icon-maskable-v2.png',512,512),('apple-touch-icon-v2.png',180,180),('ogp-v2.png',1200,630)]:
    data=(root/name).read_bytes()
    assert data[:8]==b'\x89PNG\r\n\x1a\n'
    assert struct.unpack('>II',data[16:24])==(w,h)
    print('PNG PASS',name,w,h,len(data))
print('PWA MANIFEST AND OGP PASS')
