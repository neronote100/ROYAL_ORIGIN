"""Read only the initial public list from the fixed new-posts page.

No script execution, scrolling, cookies, detail requests or pagination.
"""

import json
import urllib.parse as parse
from html.parser import HTMLParser

from snapshots import LIMIT, TAG, article_key, public_item

URL = 'https://note.com/contest/' + parse.quote(TAG, safe='') + '?f=new'
SOURCE = 'contest_new'


class PageData(HTMLParser):
    """Decode JSON string fragments from inline scripts, never execute JS."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.inline = False

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            self.inline = 'src' not in dict(attrs)

    def handle_endtag(self, tag):
        if tag == 'script':
            self.inline = False

    def handle_data(self, text):
        prefix = 'self.__next_f.push('
        text = text.strip().removesuffix(';')
        if self.inline and text.startswith(prefix) and text.endswith(')'):
            part = json.loads(text[len(prefix) : -1])
            if isinstance(part, list) and len(part) == 2 and part[0] == 1 and isinstance(part[1], str):
                self.parts.append(part[1])


def _objects(value):
    if isinstance(value, dict):
        yield value
        if 'target' in value or 'initialNoteKeys' in value:
            return
        for child in value.values():
            yield from _objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from _objects(child)


def _article(raw):
    user = raw.get('user')
    if raw.get('status') != 'published' or not isinstance(user, dict):
        raise ValueError('unpublished or missing author')
    author = user.get('urlname')
    item = public_item(
        dict(
            url=f"https://note.com/{author}/n/{raw.get('key')}",
            urlname=author,
            nickname=user.get('nickname') or user.get('name') or author,
            name=raw.get('name'),
            publishAt=raw.get('publishAt'),
            thumbnail=raw.get('eyecatchUrl'),
        )
    )
    return dict(
        id=author,
        url=item['url'],
        name=item['nickname'],
        title=item['name'],
        date=item['publishAt'][:10],
        time=item['publishAt'][11:16],
        published_at=item['publishAt'],
        thumbnail=item['thumbnail'],
    )


def _extract(raw):
    page = PageData()
    page.feed(raw.decode('utf-8'))
    page.close()
    route_ok = False
    lists = []
    indexes = []
    for line in ''.join(page.parts).split('\n'):
        key, _, value = line.partition(':')
        if not value.startswith(('[', '{')):
            continue
        record = json.loads(value)
        if key == '0' and isinstance(record, dict):
            route_ok = record.get('q') == '?f=new' and record.get('c') == [
                '',
                'contest',
                URL.split('/')[-1],
            ]
        for node in _objects(record):
            if 'initialNoteKeys' in node:
                indexes.append(node)
            target = node.get('target')
            if (
                isinstance(target, list)
                and target
                and all(isinstance(x, dict) and 'publishAt' in x for x in target)
            ):
                lists.append(target)
    if not route_ok or len(indexes) != 1 or len(lists) != 1:
        raise ValueError('missing or ambiguous list')
    index = indexes[0]
    if index.get('hashtag') != TAG or index.get('initialSortType') != 'new':
        raise ValueError('wrong tag or order')
    keys = index['initialNoteKeys']
    if not isinstance(keys, list) or len(keys) != LIMIT or len(lists[0]) != LIMIT:
        raise ValueError('incomplete window')
    rows = [_article(x) for x in lists[0]]
    if keys != [article_key(x['url']) for x in rows]:
        raise ValueError('list and index disagree')
    if any(a['published_at'] < b['published_at'] for a, b in zip(rows, rows[1:])):
        raise ValueError('nonchronological window')
    unique = {}
    for row in rows:
        key = article_key(row['url'])
        if unique.setdefault(key, row) != row:
            raise ValueError('conflicting article identity')
    return rows


def contest_items(raw):
    # Never include server data or parser messages in public errors.
    try:
        return _extract(raw)
    except (ValueError, OverflowError, RecursionError, TypeError):
        raise ValueError('invalid public new-post list') from None
