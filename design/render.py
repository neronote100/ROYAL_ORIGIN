from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
assets=root/'cloudflare/public'
src=root/'design'
with sync_playwright() as p:
    browser=p.chromium.launch()
    for file,source,w,h in [('icon-192.png','logo.svg',192,192),('icon-512.png','logo.svg',512,512),('apple-touch-icon.png','logo.svg',180,180),('icon-maskable.png','maskable.svg',512,512),('ogp-v1.png','ogp.svg',1200,630)]:
        page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
        page.set_content('<style>body{margin:0}svg{display:block;width:100vw;height:100vh}</style>'+(src/source).read_text())
        page.evaluate('document.fonts.ready')
        page.screenshot(path=str(assets/file),omit_background=False)
        page.close()
    browser.close()
