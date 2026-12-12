"""End-to-end collector tests, with an isolated disk and no network."""

import contextlib
import datetime as dt
import io
import json
import os
import subprocess
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import contest
import daily
import debut
from snapshots import TAG
from test_contest import page

NOW = dt.datetime(2026, 12, 13, 13, 38, tzinfo=debut.JST)
URL = 'https://note.com/sample/n/nabc'


def feed(*pairs):
    items = ''.join(
        f'<item><link>{url}</link><title>初投稿</title><pubDate>2026-12-12T12:00:{second:02}+09:00</pubDate></item>'
        for url, second in pairs
    )
    return f'<rss><channel>{items}</channel></rss>'.encode()


TAG_RSS = feed((URL, 10))


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch.dict(os.environ, {'ORIGIN_PUBLIC_NEW_ALLOWED': ''}))
        folder = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.state = folder / 'state.json'
        self.catalog = folder / 'catalog.json'
        self.original = dict(
            royal_members=[{'id': 'town'}],
            records=[{'id': 'town'}],
            sync_candidates=[{'id': 'sync'}],
            debuts=[
                dict(
                    id='newcomer',
                    date='2026-12-12',
                    time='10:00',
                    url='https://note.com/newcomer/n/nff',
                    tags=[TAG],
                )
            ],
            daily={},
        )
        self.catalog.write_text(json.dumps(self.original))
        stack.enter_context(patch.multiple(debut, PATH=self.catalog, STATE=self.state))
        self.clock = stack.enter_context(patch.object(debut.dt, 'datetime', wraps=dt.datetime))
        self.clock.now.return_value = NOW
        self.robots = stack.enter_context(
            patch.object(debut, 'fetch', return_value=b'User-agent: *\nDisallow: /api/*')
        )
        self.get = stack.enter_context(patch.object(debut, 'get'))
        stack.enter_context(contextlib.redirect_stdout(io.StringIO()))

    def read(self):
        return json.loads(self.state.read_text()), json.loads(self.catalog.read_text())

    def test_crash_after_reservation(self):
        self.get.side_effect = [TAG_RSS, KeyboardInterrupt()]

        def check():
            state, _ = self.read()
            self.assertTrue(state['halted'])
            self.assertEqual(state['daily_attempts'], 1)
            self.assertEqual(len(state['queue']), 1)

        with self.assertRaises(KeyboardInterrupt):
            debut.main(check)
        self.clock.now.return_value = NOW + dt.timedelta(hours=1)
        debut.main()
        self.assertEqual(self.get.call_count, 2)
        self.assertEqual(self.robots.call_count, 1)
        check()

    def test_checkpoint_rejection_before_creator(self):
        self.get.side_effect = [TAG_RSS]

        def reject():
            raise subprocess.CalledProcessError(1, 'git push')

        with self.assertRaises(subprocess.CalledProcessError):
            debut.main(reject)
        self.assertEqual(self.get.call_count, 1)

    def test_hold_retry_and_recovery(self):
        self.get.side_effect = [TAG_RSS, TimeoutError(), TAG_RSS, TAG_RSS, TAG_RSS, TAG_RSS]
        debut.main()
        state, data = self.read()
        self.assertEqual(data['debut_stats']['hold_reasons'], {'request_failed': 1})
        self.assertNotIn(URL, state['done'])
        self.clock.now.return_value = NOW + dt.timedelta(hours=1)
        debut.main()
        self.assertEqual(self.get.call_count, 3)
        self.clock.now.return_value = NOW + dt.timedelta(days=1)
        debut.main()
        state, data = self.read()
        self.assertIn(URL, state['done'])
        self.assertEqual(state['queue'], [])
        self.assertEqual(state['tries'], {})
        self.assertEqual(len(data['debuts']), len(self.original['debuts']) + 1)
        for field in ('records', 'royal_members', 'sync_candidates'):
            self.assertEqual(data[field], self.original[field])
        self.assertEqual(data['debut_stats']['feed_ranges'][TAG]['overlap'], 1)
        debut.main()
        self.assertEqual(self.get.call_count, 5)

    def test_ambiguous_is_not_done(self):
        self.get.side_effect = [TAG_RSS, feed((URL, 10), (URL + 'a', 10))]
        debut.main()
        state, data = self.read()
        self.assertEqual(state['queue'][0]['hold']['reason'], 'ambiguous_time')
        self.assertNotIn(URL, state['done'])
        self.assertEqual(data['debuts'], self.original['debuts'])

    def test_empty_tag_does_not_erase_last_good(self):
        self.clock.now.return_value = NOW.replace(minute=8)
        self.get.side_effect = [TAG_RSS, feed()]
        debut.main()
        before, _ = self.read()
        self.clock.now.return_value += dt.timedelta(hours=1)
        debut.main()
        after, data = self.read()
        self.assertEqual(data['debut_stats']['capture_failed'], 1)
        for field in ('feed_ranges', 'windows', 'queue'):
            self.assertEqual(before[field], after[field])

    def test_public_new_only_when_enabled(self):
        self.clock.now.return_value = NOW.replace(minute=8)
        os.environ['ORIGIN_PUBLIC_NEW_ALLOWED'] = 'true'
        self.get.side_effect = [page(), page()]
        debut.main()
        self.assertEqual(self.get.call_count, 1)
        self.assertEqual(self.get.call_args.args[0], contest.URL)
        self.clock.now.return_value += dt.timedelta(hours=1)
        debut.main()
        state, data = self.read()
        self.assertEqual(len(state['queue']), 50)
        self.assertNotIn('private', json.dumps(state))
        self.assertEqual(data['debut_stats']['feed_ranges'][TAG]['overlap'], 50)
        self.assertEqual(state['daily_attempts'], 0)

    def test_fallback_in_next_slot_only(self):
        os.environ['ORIGIN_PUBLIC_NEW_ALLOWED'] = 'true'
        self.clock.now.return_value = NOW.replace(minute=8)
        self.get.side_effect = [page(), page(order='popular'), TAG_RSS]
        debut.main()
        before, _ = self.read()
        self.clock.now.return_value += dt.timedelta(hours=1)
        debut.main()
        after, data = self.read()
        self.assertEqual(self.get.call_count, 2)
        self.assertEqual(before['feed_ranges'], after['feed_ranges'])
        self.assertTrue(data['debut_stats']['contest_suspended'])
        self.clock.now.return_value += dt.timedelta(hours=1)
        debut.main()
        self.assertTrue(self.get.call_args.args[0].endswith('/rss'))
        self.assertEqual(self.read()[1]['debut_stats']['feed_ranges'][TAG]['source'], 'tag_rss')

    def test_rss_override_and_restore(self):
        self.clock.now.return_value = NOW.replace(minute=8)
        self.state.write_text(json.dumps(dict(contest_suspended=True)))
        self.get.side_effect = [TAG_RSS, page()]
        os.environ['ORIGIN_PUBLIC_NEW_ALLOWED'] = 'false'
        debut.main()
        self.assertTrue(self.get.call_args.args[0].endswith('/rss'))
        self.assertNotIn('contest_suspended', self.read()[0])
        self.clock.now.return_value += dt.timedelta(hours=1)
        os.environ['ORIGIN_PUBLIC_NEW_ALLOWED'] = 'true'
        debut.main()
        self.assertEqual(self.get.call_args.args[0], contest.URL)
        self.assertEqual(self.get.call_count, 2)

    def test_timeout_does_not_disable_new_list_permanently(self):
        os.environ['ORIGIN_PUBLIC_NEW_ALLOWED'] = 'true'
        self.clock.now.return_value = NOW.replace(minute=8)
        self.get.side_effect = [TimeoutError(), TAG_RSS, page()]
        debut.main()
        self.assertEqual(self.get.call_count, 1)
        self.clock.now.return_value += dt.timedelta(hours=1)
        debut.main()
        self.assertTrue(self.get.call_args.args[0].endswith('/rss'))
        self.clock.now.return_value += dt.timedelta(days=1)
        debut.main()
        self.assertEqual(self.get.call_args.args[0], contest.URL)
        self.assertFalse(self.read()[1]['debut_stats']['contest_suspended'])

    def test_retry_after_across_midnight(self):
        os.environ['ORIGIN_PUBLIC_NEW_ALLOWED'] = 'true'
        self.clock.now.return_value = NOW.replace(hour=23, minute=58)
        until = daily.retry_time('7200')
        self.assertEqual(until, '2026-12-14T01:58:00+09:00')
        self.assertEqual(daily.retry_time('Sun, 13 Dec 2026 16:58:00 GMT'), until)
        self.assertIsNone(daily.retry_time('invalid'))
        self.get.side_effect = [daily.Halt('note access limited: 429', until), page()]
        debut.main()
        self.assertEqual(self.read()[1]['note_retry_after'], until)
        self.clock.now.return_value += dt.timedelta(minutes=40)
        debut.main()
        self.assertEqual(self.get.call_count, 1)
        self.assertEqual(self.robots.call_count, 1)
        self.clock.now.return_value += dt.timedelta(minutes=90)
        debut.main()
        self.assertEqual(self.get.call_count, 2)
        self.assertNotIn('note_retry_after', self.read()[1])

    def test_retry_after_header_reaches_collector(self):
        error = urllib.error.HTTPError(URL, 429, 'limit', {'Retry-After': '86400'}, None)
        with patch.object(daily.opener, 'open', side_effect=error), patch.object(daily.time, 'sleep'):
            with self.assertRaises(daily.Halt) as halted:
                daily.fetch(URL)
        self.assertEqual(halted.exception.retry_after, (NOW + dt.timedelta(days=1)).isoformat())

    def test_no_fallback_on_denial(self):
        os.environ['ORIGIN_PUBLIC_NEW_ALLOWED'] = 'true'
        self.get.side_effect = daily.Halt('note access limited: 429')
        debut.main()
        self.clock.now.return_value += dt.timedelta(hours=1)
        debut.main()
        self.assertEqual(self.get.call_count, 1)
        self.assertTrue(self.read()[0]['halted'])

    def test_migration_day_cap(self):
        self.clock.now.return_value = NOW - dt.timedelta(days=1)
        self.state.write_text(json.dumps(dict(last_day='2026-12-12', daily_attempts=12)))
        self.get.side_effect = [TAG_RSS]
        debut.main()
        self.assertEqual(self.get.call_count, 1)
        self.assertEqual(self.read()[0]['daily_attempts'], 12)

    def test_halt_preserved(self):
        self.get.side_effect = [TAG_RSS, daily.Halt('note access limited: 429')]
        debut.main()
        self.clock.now.return_value += dt.timedelta(hours=1)
        debut.main()
        state, data = self.read()
        self.assertEqual(self.get.call_count, 2)
        self.assertTrue(state['halted'])
        self.assertTrue(data['debut_stats']['stopped'])
        self.assertNotIn(URL, state['done'])

    def test_denied_by_daily(self):
        self.original['daily'].update(last_day='2026-12-13', stopped=True)
        self.catalog.write_text(json.dumps(self.original))
        debut.main()
        self.robots.assert_not_called()

    def test_access_limits(self):
        for code in (401, 403, 429, 503):
            error = urllib.error.HTTPError(URL, code, 'limit', {}, None)
            with (
                patch.object(daily.opener, 'open', side_effect=error),
                patch.object(daily.time, 'sleep'),
                self.assertRaises(daily.Halt),
            ):
                daily.fetch(URL)
        with self.assertRaises(daily.Halt):
            daily.get(URL, [('disallow', '/')])

    def test_legacy_needs_tag_evidence(self):
        x = debut.rss_items(TAG_RSS)[0]
        x['tags'] = [TAG]
        self.assertEqual(debut.rss_record([x], x, '2026-12-13'), ('tag_unverified', None))
        self.assertEqual(debut.verification_order({URL: x}, NOW), [])
        self.assertEqual(debut.first_rss([dict(x, url=URL + 'a')], x), 'missing_article')
        self.assertEqual(debut.first_rss([dict(x, date='2026-12-11')], x), 'time_mismatch')
        self.assertEqual(debut.first_rss([x, dict(x, date='2026-12-11')], x), 'incomplete_feed')
