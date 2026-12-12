"""Public metadata shared by the two offline readers and the RSS collector."""

import datetime as dt
import re
import urllib.parse as p

from collect import ARTICLE, JST

TAG = 'はじめてのnote'
FORMAT = 'royal-origin-hashtag-v1'
LIMIT = 50
HOSTS = {'assets.st-note.com', 'images.st-note.com', 'note-cdn.com'}


def image_url(value):
    if not isinstance(value, str) or len(value) >= 2500:
        return None
    try:
        u = p.urlsplit(value)
    except ValueError:
        return None
    if u.scheme == 'https' and u.netloc in HOSTS and not u.fragment:
        return value
    return None


def article_key(url):
    return url.rsplit('/', 1)[-1]


def instant(value):
    # Reader exports are ISO instants. Never guess a timezone or a missing time.
    if not isinstance(value, str) or not re.match(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', value):
        raise ValueError('missing timestamp')
    date = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if date.tzinfo is None:
        raise ValueError('missing timezone')
    return date.astimezone(JST).isoformat(timespec='seconds')


def public_item(row):
    if not isinstance(row, dict):
        raise ValueError('invalid item')
    url = row.get('url')
    match = isinstance(url, str) and ARTICLE.fullmatch(url)
    if not match or row.get('urlname') != match[1]:
        raise ValueError('invalid article identity')
    title, name = row.get('name'), row.get('nickname', '')
    if not isinstance(title, str) or not isinstance(name, str):
        raise ValueError('invalid metadata')
    return dict(
        url=url,
        urlname=match[1],
        name=title[:300],
        nickname=name[:120] or match[1],
        publishAt=instant(row.get('publishAt')),
        thumbnail=image_url(row.get('thumbnail')),
    )


def snapshot(payload):
    """Apply the raw window before any filtering, including duplicate removal."""
    if not isinstance(payload, dict) or payload.get('format') != FORMAT or payload.get('hashtag') != TAG:
        raise ValueError('invalid format or hashtag')
    source = payload.get('source', 'swipe_reader')
    if (
        source not in ('swipe_reader', 'comment_reader')
        or payload.get('order', 'new') != 'new'
        or payload.get('partial')
        or payload.get('cancelled')
        or payload.get('includeLiked', True) is not True
    ):
        raise ValueError('incomplete or filtered export')
    items = payload.get('items')
    if not isinstance(items, list) or not 1 <= len(items) <= 200:
        raise ValueError('invalid window')
    if len(items) > LIMIT and 'order' not in payload:
        raise ValueError('ambiguous raw window')
    captured = instant(payload['capturedAt']) if 'capturedAt' in payload else None
    rows = [public_item(row) for row in items[:LIMIT]]
    if source == 'comment_reader':
        for raw, row in zip(items, rows):
            before = raw.get('previousArticle')
            if before is None:
                continue
            url = before.get('url') if isinstance(before, dict) else None
            match = isinstance(url, str) and ARTICLE.fullmatch(url)
            if not match or match[1] != row['urlname'] or url == row['url']:
                raise ValueError('invalid previous article')
            published = instant(before.get('publishAt'))
            if published >= row['publishAt']:
                raise ValueError('previous article is not earlier')
            row['previousArticle'] = dict(url=url, publishAt=published)
    if captured and any(row['publishAt'] > captured for row in rows):
        raise ValueError('article newer than snapshot')
    if payload.get('order') == 'new' and any(
        a['publishAt'] < b['publishAt'] for a, b in zip(rows, rows[1:])
    ):
        raise ValueError('unexpected order')
    # Older v1 exports omitted order and capturedAt.
    rows.sort(key=lambda row: row['publishAt'], reverse=True)
    return source, captured, rows


def measure(state, source, rows, sampled_at):
    """Compare only like-for-like windows. Keep article keys out of the catalog."""
    windows = state.setdefault('windows', {})
    previous = windows.get(source)
    keys = sorted({article_key(row['url']) for row in rows})
    times = [row.get('published_at') or row['publishAt'] for row in rows]
    overlap = len(set(previous['keys']).intersection(keys)) if previous else None
    result = dict(
        source=source,
        sampled_at=sampled_at,
        count=len(rows),
        unique=len(keys),
        oldest=min(times),
        newest=max(times),
        overlap=overlap,
        possible_gap=overlap == 0,
    )
    if not previous or sampled_at >= previous['sampled_at']:
        windows[source] = dict(keys=keys, sampled_at=sampled_at)
    return result
