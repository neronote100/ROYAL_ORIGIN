"""Write a local, metadata-only CSV of the current backlog and registered debuts."""

import csv
import json
import sys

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
    for row in sorted((queue | registered).values(), key=stamp, reverse=True):
        if known_older(seen, row):
            verdict = 'local_older'
        elif row['url'] in registered and row.get('status') in ('rss_single', 'rss_oldest'):
            verdict = 'single_match' if row['status'] == 'rss_single' else 'oldest_match'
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


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8-sig', newline='')
    write_csv(report(json.loads(STATE.read_text()), json.loads(PATH.read_text())), sys.stdout)
