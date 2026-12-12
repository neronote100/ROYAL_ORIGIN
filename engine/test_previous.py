import csv
import datetime as dt
import io
import json
import unittest
from collections import Counter

from comment_reader import convert
from debut import JST, capture, index_queue, known_older, reader_items, rss_record, verification_order
from previous import index_articles, previous_status
from previous_report import report, write_csv
from reader_import import merge_exports
from snapshots import TAG

DAY = '2026-12-12'
NOW = dt.datetime(2026, 12, 12, 13, 30, tzinfo=JST)


def post(key, time, author='x'):
    return dict(
        key=key,
        url=f'https://note.com/{author}/n/{key}',
        publishedAt=f'{DAY}T{time}+09:00',
        title='not needed',
        unresolved=['not needed'],
        commentCount=17,
    )


def bundle(articles, creators=None):
    rows = [
        dict(
            key=a['key'],
            articleUrl=a['url'],
            publishedAt=a['publishedAt'],
            authorUrlname='x',
            authorName='X',
            title='日記',
        )
        for a in articles
    ]
    return dict(
        capturedAt=NOW.isoformat(),
        creatorArticles=creators or [],
        pages=[
            dict(
                page=1,
                count=len(rows),
                sourceType='hashtag',
                source='#' + TAG,
                nextPage=None,
                articles=rows,
            )
        ],
    )


def lead(key, time):
    item = reader_items(convert(bundle([post(key, time)])), DAY)[0]
    item.pop('reader_reported')
    item.pop('reader_sources')
    item['trusted_tag'] = True
    return item


class PreviousTest(unittest.TestCase):
    def test_index_matches_owner_key_and_time(self):
        old = post('na', '11:00:00')
        current = post('nb', '11:00:01')
        later = post('nc', '11:00:02')
        other = post('nd', '10:00:00', 'different')
        index = index_articles([later, other, old, current, current])
        self.assertEqual(len(index), 2)
        self.assertEqual(
            index[(later['url'], later['publishedAt'])],
            dict(url=current['url'], publishAt=current['publishedAt']),
        )
        self.assertNotIn((old['url'], old['publishedAt']), index)
        for changed in [
            dict(old, key='wrong'),
            dict(old, publishedAt=None),
            dict(old, publishedAt=current['publishedAt']),
        ]:
            self.assertFalse(index_articles([current, changed]))
        self.assertFalse(index_articles([old, current, dict(old, publishedAt=later['publishedAt'])]))

    def test_creator_index_is_a_hint_without_body(self):
        old = post('na', '11:00:00')
        current = post('nb', '11:00:01')
        payload = convert(bundle([current], [current, old]))
        self.assertEqual(
            payload['items'][0]['previousArticle'], dict(url=old['url'], publishAt=old['publishedAt'])
        )
        self.assertNotIn('not needed', json.dumps(payload))
        self.assertNotIn('commentCount', json.dumps(payload))
        state, data = {}, {}
        merge_exports(state, data, [json.dumps(payload).encode()], DAY, set())
        queue = {x['url']: x for x in state['queue']}
        self.assertEqual(verification_order(queue, NOW), [])
        self.assertEqual(queue[current['url']]['hold']['reason'], 'reported_older')
        self.assertFalse(state.get('done'))
        # Independent RSS evidence must be able to replace a provider hint.
        capture([lead('nb', '11:00:01')], TAG, DAY, DAY, set(), {}, set(), queue, {}, Counter())
        self.assertEqual(len(verification_order(queue, NOW)), 1)

    def test_missing_target_or_bad_witness(self):
        old = post('na', '11:00:00')
        current = post('nb', '11:00:01')
        payload = convert(bundle([current], [old, post('nb', '11:00:02')]))
        item = payload['items'][0]
        self.assertNotIn('previousArticle', item)
        for invalid in [
            dict(url=current['url'], publishAt=old['publishedAt']),
            dict(url=old['url'], publishAt=current['publishedAt']),
            dict(url=post('nc', '11:00:00', 'different')['url'], publishAt=old['publishedAt']),
            True,
        ]:
            item['previousArticle'] = invalid
            self.assertEqual(reader_items(payload, DAY), [])

    def test_tag_window_alone_is_one_sided(self):
        old, current = post('na', '11:00:00'), post('nb', '11:00:01')
        rows = convert(bundle([current, old]))['items']
        self.assertEqual(rows[0]['previousArticle']['url'], old['url'])
        self.assertNotIn('previousArticle', rows[1])
        self.assertIsNone(previous_status('missing_article'))
        self.assertIsNone(previous_status('full_feed'))
        self.assertIsNone(previous_status('ambiguous_time'))
        self.assertIs(previous_status('older_post'), True)
        self.assertIs(previous_status('oldest_match'), False)

    def test_legacy_minute_within_same_minute_is_unknown(self):
        old = lead('na', '11:00:00')
        old.pop('published_at')
        current = lead('nb', '11:00:59')
        later = lead('nc', '11:01:00')
        seen = {}
        index_queue(seen, {x['url']: x for x in [later, current, old]}, DAY)
        self.assertFalse(known_older(seen, current))
        self.assertTrue(known_older(seen, later))
        # A supplied row alone must never be promoted to a trusted observation.
        old.pop('trusted_tag')
        untrusted = {}
        index_queue(untrusted, {old['url']: old}, DAY)
        self.assertEqual(untrusted, {})

    def test_local_report(self):
        old = lead('na', '11:00:00')
        later = lead('nb', '11:00:01')
        _, record = rss_record([old, later], old, DAY)
        self.assertIs(record['has_previous'], False)
        rows = list(report(dict(queue=[later, old], last_day=DAY), dict(debuts=[])))
        self.assertEqual([r['has_previous'] for r in rows], [True, None])
        rows = list(report(dict(queue=[later], last_day=DAY), dict(debuts=[record])))
        self.assertIs(rows[-1]['has_previous'], False)
        self.assertIs(rows[0]['has_previous'], True)
        out = io.StringIO()
        write_csv(rows, out)
        self.assertEqual(len(list(csv.reader(out.getvalue().splitlines()))), 3)
        self.assertNotIn('日記', out.getvalue())
