"""Offline projection of already-authorized Comment Reader source pages.

Run locally on stdin. No network, file uploads, event checks or raw page storage.
"""

import json
import sys

from snapshots import FORMAT, LIMIT, TAG, article_key, instant, public_item, snapshot


def convert(bundle):
    if not isinstance(bundle, dict) or not isinstance(bundle.get('pages'), list):
        raise ValueError('missing pages')
    if (
        bundle.get('partial')
        or bundle.get('cancelled')
        or bundle.get('includeLiked', True) is not True
        or bundle.get('order', 'new') != 'new'
    ):
        raise ValueError('incomplete or filtered input')
    result = dict(
        format=FORMAT,
        source='comment_reader',
        hashtag=TAG,
        order='new',
        capturedAt=instant(bundle.get('capturedAt')),
        items=[],
    )
    for number, page in enumerate(bundle['pages'], start=1):
        if (
            not isinstance(page, dict)
            or page.get('ok', True) is not True
            or page.get('partial')
            or page.get('cancelled')
            or page.get('includeLiked', True) is not True
            or page.get('order', 'new') != 'new'
            or page.get('sourceType') != 'hashtag'
            or page.get('source') != '#' + TAG
            or page.get('page') != number
            or 'nextPage' not in page
        ):
            raise ValueError('failed, missing or unexpected page')
        articles = page.get('articles')
        if not isinstance(articles, list) or not articles or page.get('count') != len(articles):
            raise ValueError('empty or incomplete page')
        for article in articles[: LIMIT - len(result['items'])]:
            if not isinstance(article, dict):
                raise ValueError('invalid article')
            item = public_item(
                dict(
                    url=article.get('articleUrl'),
                    urlname=article.get('authorUrlname'),
                    name=article.get('title'),
                    nickname=article.get('authorName'),
                    publishAt=article.get('publishedAt'),
                )
            )
            if article_key(item['url']) != article.get('key'):
                raise ValueError('article key mismatch')
            result['items'].append(item)
        if len(result['items']) == LIMIT or page['nextPage'] is None:
            snapshot(result)
            return result
        if str(page['nextPage']) != str(number + 1):
            raise ValueError('cycle or gap in pagination')
    raise ValueError('missing next page')


if __name__ == '__main__':
    try:
        raw = sys.stdin.buffer.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ValueError('input too large')
        print(json.dumps(convert(json.loads(raw)), ensure_ascii=False, separators=(',', ':')))
    except (ValueError, OverflowError, RecursionError):
        sys.exit('Invalid or incomplete Comment Reader input. No snapshot exported.')
