"""Optional offline calendar checks. Run from the repo root with Playwright and Chromium."""

import json
import shutil
from pathlib import Path

from playwright.sync_api import sync_playwright

catalog = json.load(open('site/data/catalog.json'))
worker = 'https://royal-origin-api.nero-prince.workers.dev/catalog'
date = '2026-12-12'


def row(i):
    return dict(
        id=f'u{i}',
        date=date,
        name=f'名前{i}',
        title='記事' + str(i) + 'あ' * 90,
        royal=False,
        thumbnail='https://assets.st-note.com/image.png',
        url=f'https://note.com/u{i}/n/n{i:x}',
        time='08:00',
        published_at=f'2026-12-12T08:00:{i % 60:02d}+09:00',
        followers=42 if i == 11 else None,
    )


def run():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shutil.which('chromium'))
        for width in (320, 390, 1024):
            page = b.new_page(viewport={'width': width, 'height': 900})
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            data = {
                **catalog,
                'sync_candidates': [],
                'records': [],
                'debuts': [row(i) for i in range(151)],
            }
            data['debut_stats'].update(queued=47, held=22)
            hits = []

            def serve(route):
                url = route.request.url
                if url == worker:
                    hits.append(url)
                    return route.fulfill(json=data, headers={'Access-Control-Allow-Origin': '*'})
                if url.startswith('https://assets.st-note.com/'):
                    return route.fulfill(
                        content_type='image/svg+xml',
                        body='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50"/>',
                    )
                if url.startswith('https://origin.test/'):
                    name = 'calendar-ui.js' if 'calendar-ui.js' in url else 'index.html'
                    return route.fulfill(path=Path('site') / name)
                raise AssertionError(url)

            page.route('**/*', serve)
            page.goto('https://origin.test/?date=2026-12-11')
            page.locator('#cal button[aria-label^="2026-12-12 "]').click()
            assert page.locator('article.entry').count() == 50
            assert page.locator('.entry-title').first.get_attribute('href') == page.locator(
                '.entry-thumb'
            ).first.get_attribute('href')
            assert page.locator('.entry-title').first.get_attribute('href').split('/')[3] in [
                'u59',
                'u119',
            ]
            assert page.locator('.entry-thumb img').count() == 50
            assert page.locator('.entry .crown').count() == 0
            assert '保留 22件' in page.locator('#debutStats').text_content()
            overflow = page.evaluate("document.documentElement.scrollWidth-innerWidth")
            print(width, 'overflow', overflow, 'entries', page.locator('#rangeLabel').inner_text())
            assert overflow == 0
            for n in (50, 50, 1):
                page.locator('#nextPageTop').click()
                assert page.locator('.entry').count() == n
            page.locator('#prevPage').click()
            assert page.locator('.entry').count() == 50
            page.select_option('#sort', 'followers')
            assert page.locator('.entry-title').first.get_attribute('href') == row(11)['url']
            page.fill('#q', '名前101')
            assert page.locator('.entry').count() == 1
            page.fill('#q', '記事150')
            assert page.locator('.entry').count() == 1
            page.locator('#all').click()
            page.locator('#recent').click()
            page.locator('#today').click()
            assert len(hits) == 1 and not errors, (hits, errors)
            page.close()
        b.close()


run()
