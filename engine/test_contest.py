import json
import unittest

from contest import URL, contest_items
from debut import rss_record
from previous_report import window_report
from snapshots import TAG


def article(i):
    return dict(
        key=f'n{i:x}',
        name=f'記事{i}',
        publishAt=f'2026-12-12T13:00:{59 - i:02}+09:00',
        status='published',
        user=dict(urlname=f'user{i}', nickname=None, name='名前'),
        body='private',
        description='private',
        likeCount=100,
        isLiked=True,
        eyecatchUrl='https://assets.st-note.com/test.png',
    )


def page(rows=None, order='new', tag=TAG, query='?f=new', keys=None):
    if rows is None:
        rows = [article(i) for i in range(50)]
    index = dict(
        initialNoteKeys=keys if keys is not None else [r['key'] for r in rows],
        hashtag=tag,
        initialSortType=order,
    )
    route = dict(c=['', 'contest', URL.split('/')[-1]], q=query)
    frames = (
        '0:'
        + json.dumps(route)
        + '\na:'
        + json.dumps([{'target': rows}])
        + '\nb:'
        + json.dumps([index])
        + '\n'
    )
    return ''.join(
        '<script>self.__next_f.push(' + json.dumps([1, part]) + ')</script>'
        for part in [frames[:500], frames[500:]]
    ).encode()


class ContestTest(unittest.TestCase):
    def test_new_public_metadata(self):
        items = contest_items(page())
        self.assertEqual(len(items), 50)
        self.assertEqual(items[0]['published_at'], '2026-12-12T13:00:59+09:00')
        self.assertEqual(items[0]['name'], '名前')
        self.assertEqual(items[0]['url'], 'https://note.com/user0/n/n0')
        self.assertNotIn('private', json.dumps(items))
        self.assertNotIn('like', json.dumps(items).lower())
        x = dict(items[0], trusted_tag=True, official_sources=['contest_new'], tags=[TAG])
        result = rss_record([items[0]], x, '2026-12-12')[1]
        self.assertEqual(result['tag_sources'], ['contest_new'])
        self.assertEqual(result['source'], 'contest_new_and_creator_rss')

    def test_partial_or_wrong_page(self):
        for fragment in [
            page(order='popular'),
            page(tag='初投稿'),
            page(query='?f=hot'),
            page(rows=[article(0)]),
            page(keys=['n1'] * 50),
            page() + page(),
            b'<html><body>missing data</body></html>',
            page()[:-60],
        ]:
            with self.assertRaises(ValueError):
                contest_items(fragment)

    def test_reject_invalid_rows(self):
        for bad in [
            dict(status='draft'),
            dict(publishAt=None),
            dict(user=None),
            dict(user=dict(urlname='../test')),
            dict(publishAt='2026-12-13T00:00:00Z'),
        ]:
            rows = [article(i) for i in range(50)]
            rows[1].update(bad)
            with self.assertRaises(ValueError):
                contest_items(page(rows))

    def test_duplicate_counts_toward_limit(self):
        rows = [article(i) for i in range(50)]
        rows[1] = rows[0]
        self.assertEqual(len(contest_items(page(rows))), 50)
        self.assertEqual(len(window_report(contest_items(page(rows)), {}, {})), 49)
        rows[1] = dict(rows[0], user=dict(urlname='alias'))
        with self.assertRaises(ValueError):
            contest_items(page(rows))

    def test_catalog_time_mismatch_does_not_confirm(self):
        rows = contest_items(page())
        saved = dict(rows[0], status='rss_single', published_at='2026-12-12T13:00:01+09:00')
        first = window_report(rows, {}, dict(debuts=[saved]))[0]
        self.assertIsNone(first['has_previous'])
        self.assertEqual(first['published'], rows[0]['published_at'])

    def test_only_prior_posts_known(self):
        rows = [article(i) for i in range(50)]
        rows[1]['user'] = rows[0]['user']
        prior = dict(url='https://note.com/user2/n/nfff', stamp='2026-12-01T00:00:00+09:00')
        state = dict(observed={'user2': prior})
        result = window_report(contest_items(page(rows)), state, {})
        self.assertEqual([row['has_previous'] for row in result[:4]], [True, None, True, None])
        self.assertEqual(state, dict(observed={'user2': prior}))
