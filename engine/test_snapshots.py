import datetime as dt
import json
import unittest

from comment_reader import convert
from debut import JST, reader_items, rss_record, verification_order
from reader_import import merge_exports
from snapshots import FORMAT, TAG

TODAY = '2026-12-12'
NOW = dt.datetime(2026, 12, 12, 13, 38, tzinfo=JST)


def item(i):
    return dict(
        url=f'https://note.com/user{i}/n/n{i:x}',
        urlname=f'user{i}',
        name='記事',
        nickname='作者',
        publishAt=(NOW - dt.timedelta(seconds=i)).isoformat(),
    )


def export(start=0, **kw):
    return dict(
        format=FORMAT, hashtag=TAG, order='new', items=[item(i) for i in range(start, start + 50)], **kw
    )


def page(number, indices, following):
    articles = []
    for i in indices:
        row = item(i)
        articles.append(
            dict(
                articleUrl=row['url'],
                key=f'n{i:x}',
                authorUrlname=row['urlname'],
                authorName=row['nickname'],
                title=row['name'],
                publishedAt=row['publishAt'],
                preview='private',
                likeCount=51,
                liked=True,
                cookie='private',
            )
        )
    return dict(
        ok=True,
        sourceType='hashtag',
        source='#' + TAG,
        page=number,
        nextPage=following,
        articles=articles,
        count=len(articles),
    )


def raw(payload):
    return json.dumps(payload).encode()


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        self.bundle = dict(
            capturedAt=NOW.isoformat(), pages=[page(1, range(25), '2'), page(2, range(24, 52), 3)]
        )

    def test_comment_reader_first_50(self):
        payload = convert(self.bundle)
        self.assertEqual(len(payload['items']), 50)
        self.assertNotIn('private', json.dumps(payload))
        self.assertNotIn('like', json.dumps(payload))
        state, data = {}, {}
        stats = merge_exports(state, data, [raw(payload)], TODAY, set())
        self.assertEqual(stats['new'], 49)
        self.assertEqual(state['queue'][-1]['id'], 'user48')
        first = state['queue'][0]
        self.assertEqual(rss_record([first], first, TODAY)[1]['tag_sources'], ['comment_reader'])
        self.assertEqual(data['debut_stats']['reader_windows']['comment_reader']['count'], 50)

    def test_fail_closed(self):
        for change in (
            dict(source='#自己紹介'),
            dict(sourceType='magazine'),
            dict(count=0),
            dict(articles=[], count=0),
            dict(nextPage=1),
            dict(nextPage=3),
            dict(ok=False),
            dict(partial=True),
            dict(page=2),
            dict(nextPage='invalid'),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                convert({**self.bundle, 'pages': [{**self.bundle['pages'][0], **change}]})
        with self.assertRaises(ValueError):
            convert({**self.bundle, 'pages': self.bundle['pages'][:1]})
        self.bundle['pages'][0]['articles'][0]['key'] = 'n999'
        with self.assertRaises(ValueError):
            convert(self.bundle)

    def test_filtered_or_cancelled_bundle(self):
        for flag in (
            dict(cancelled=True),
            dict(partial=True),
            dict(order='popular'),
            dict(includeLiked=False),
        ):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                convert({**self.bundle, **flag})
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                convert({**self.bundle, 'pages': [{**page(1, range(5), None), **flag}]})

    def test_exhausted_feed(self):
        self.bundle['pages'] = [page(1, range(5), None)]
        self.assertEqual(len(convert(self.bundle)['items']), 5)

    def test_overlap_and_replay(self):
        state, data = {}, {}
        for start, expected in [(0, None), (25, 25), (75, 0)]:
            payload = raw(export(start))
            stats = merge_exports(state, data, [payload], TODAY, set())
            self.assertEqual(stats['new'], 50 - (expected or 0))
            report = data['debut_stats']['reader_windows']['swipe_reader']
            self.assertEqual(report['overlap'], expected)
            self.assertEqual(report['possible_gap'], expected == 0)
            self.assertEqual(len(state['queue']), start + 50)
            saved = json.dumps([state, data])
            self.assertEqual(merge_exports(state, data, [payload], TODAY, set())['new'], 0)
            self.assertEqual(json.dumps([state, data]), saved)

    def test_window_precedes_exclusion(self):
        payload = export()
        payload['items'][1] = item(0)
        payload['items'][2]['name'] = '復帰しました'
        payload['items'].append(item(50))
        self.assertEqual(len(reader_items(payload, TODAY)), 48)
        self.assertEqual(reader_items(payload, TODAY)[-1]['id'], 'user49')
        for change in (
            dict(order='popular'),
            dict(partial=True),
            dict(includeLiked=False),
            dict(hashtag='#' + TAG),
            dict(items=[item(1), item(0)]),
            dict(items=[{'url': 'bad'}]),
            dict(items=[{**item(0), 'publishAt': '2026-12-12'}]),
        ):
            self.assertEqual(reader_items({**payload, **change}, TODAY), [])

    def test_jst_boundary(self):
        p = export()
        p['items'] = [
            {**item(i), 'publishAt': t}
            for i, t in enumerate(
                ['2026-12-04T15:00:01Z', '2026-12-04T15:00:00Z', '2026-12-04T14:59:59Z']
            )
        ]
        rows = reader_items(p, TODAY)
        self.assertEqual(
            [r['published_at'] for r in rows], ['2026-12-05T00:00:01+09:00', '2026-12-05T00:00:00+09:00']
        )

    def test_alias_and_registered(self):
        state, data = {}, dict(sync_candidates=[dict(id='user2')])
        payload = export()
        payload['items'] = [item(1), item(2), item(3)]
        merge_exports(state, data, [raw(payload)], TODAY, {'user3'})
        payload['items'] = [{**item(1), 'url': 'https://note.com/alias/n/n1', 'urlname': 'alias'}]
        stats = merge_exports(state, data, [raw(payload)], TODAY, set())
        self.assertEqual(stats['duplicate'], 1)
        self.assertEqual(len(state['queue']), 1)
        self.assertEqual(state['queue'][0]['id'], 'user1')

    def test_oldest_for_same_author(self):
        rows = reader_items(export(), TODAY)[:2]
        rows[1].update(id='user0', url='https://note.com/user0/n/n1')
        queue = {r['url']: r for r in rows}
        self.assertEqual(verification_order(queue, NOW), [rows[1]])
        self.assertEqual(len(queue), 2)
