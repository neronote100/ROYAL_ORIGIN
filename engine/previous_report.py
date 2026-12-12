"""Write a local, metadata-only CSV of the current backlog and registered debuts."""

import argparse
import csv
import json
import sys

from contest import contest_items
from debut import PATH, STATE, index_queue, known_older, observe, stamp
from previous import previous_status


def report(state, catalog):
    queue = {row['url']: row for row in state.get('queue', [])}
    seen = {key: dict(value) for key, value in state.get('observed', {}).items()}
    registered = {row['url']: row for row in catalog.get('debuts', [])}
    index_queue(seen, queue, state.get('last_day'))
    for row in registered.values():
        if row.get('status') in ('rss_single', 'rss_oldest'):
            observe(seen, row, row.get('checked'))
    for row in sorted((registered | queue).values(), key=stamp, reverse=True):
        saved = registered.get(row['url'])
        if known_older(seen, row):
            verdict = 'local_older'
        elif (
            saved
            and saved.get('status') in ('rss_single', 'rss_oldest')
            and saved['date'] == row['date']
            and saved['time'] == row['time']
            and (not saved.get('published_at') or stamp(saved) == stamp(row))
        ):
            verdict = 'single_match' if saved['status'] == 'rss_single' else 'oldest_match'
        else:
            verdict = 'unknown'
        yield dict(
            url=row['url'],
            author=row['id'],
            published=row.get('published_at') or row['date'] + 'T' + row['time'] + '+09:00',
            has_previous=previous_status(verdict),
        )


def write_csv(rows, stream):
    labels = {True: 'あり', False: '公開RSS内になし', None: '未確認'}
    writer = csv.writer(stream)
    writer.writerow(['記事URL', '投稿者ID', '公開日時（JST）', '先行投稿'])
    for row in rows:
        writer.writerow([row['url'], row['author'], row['published'], labels[row['has_previous']]])


def window_report(items, state, catalog):
    """Only rows in the supplied list, enhanced with existing public evidence."""
    queue = {row['url']: row for row in state.get('queue', [])}
    for row in items:
        queue[row['url']] = dict(row, trusted_tag=True)
    by_url = {r['url']: r for r in report(dict(state, queue=list(queue.values())), catalog)}
    return [by_url[url] for url in dict.fromkeys(row['url'] for row in items)]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--new-page', action='store_true', help='Only the initial new list from HTML on stdin'
    )
    args = parser.parse_args()
    state, catalog = json.loads(STATE.read_text()), json.loads(PATH.read_text())
    if args.new_page:
        page = sys.stdin.buffer.read(3_000_001)
        if len(page) > 3_000_000:
            sys.exit('HTML exceeds size limit')
        rows = window_report(contest_items(page), state, catalog)
    else:
        rows = report(state, catalog)
    sys.stdout.reconfigure(encoding='utf-8-sig', newline='')
    write_csv(rows, sys.stdout)
