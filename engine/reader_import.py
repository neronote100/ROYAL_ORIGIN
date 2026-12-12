"""Import user-supplied public hashtag search exports without contacting note."""

import datetime as dt
import hashlib
import json
import os

from debut import JST, PATH, ROOT, STATE, candidates, index_queue, known_older, save
from snapshots import article_key, measure, snapshot


def merge_exports(state, data, files, today, exclude):
    queue = {item['url']: item for item in state.get('queue', [])}
    by_key = {article_key(url): item for url, item in queue.items()}
    done = {article_key(url) for url in state.get('done', [])}
    registered = data.get('debuts', []) + data.get('sync_candidates', []) + data.get('records', [])
    accepted = {r['id'] for r in registered}
    done.update(article_key(r['url']) for r in registered if r.get('url'))
    seen = dict(state.get('observed', {}))
    index_queue(seen, queue, today)
    processed = set(state.get('reader_import_hashes', []))
    stats = dict(files=0, rows=0, new=0, duplicate=0, excluded=0, invalid=0)
    imported_at = dt.datetime.now(JST).isoformat(timespec='seconds')
    batches = []
    for raw in files:
        if len(raw) > 500000:
            stats['invalid'] += 1
            continue
        digest = hashlib.sha256(raw).hexdigest()
        if digest in processed:
            continue
        try:
            source, captured, items = snapshot(json.loads(raw))
        except (ValueError, OverflowError, RecursionError):
            stats['invalid'] += 1
            continue
        processed.add(digest)
        batches.append((captured or imported_at, source, items, captured))
    for sampled_at, source, items, captured in sorted(batches, key=lambda batch: batch[0]):
        stats['files'] += 1
        window = measure(state, source, items, sampled_at)
        window['captured_at'] = captured
        windows = data.setdefault('debut_stats', {}).setdefault('reader_windows', {})
        if sampled_at >= windows.get(source, {}).get('sampled_at', ''):
            windows[source] = window
        rows = candidates(source, items, today)
        stats['rows'] += len(rows)
        for x in rows:
            url = x['url']
            key = article_key(url)
            if x['id'] in exclude or x['id'] in accepted or key in done or known_older(seen, x):
                stats['excluded'] += 1
                continue
            if key in by_key:
                stats['duplicate'] += 1
                item = by_key[key]
                if item['url'] != url:
                    continue
                if (
                    x.get('reported_previous')
                    and not item.get('trusted_tag')
                    and item.get('published_at') == x['published_at']
                ):
                    item['reported_previous'] = x['reported_previous']
                item['reader_reported'] = True
                item['reader_sources'] = sorted(set(item.get('reader_sources', [])) | {source})
                if not item.get('thumbnail'):
                    item['thumbnail'] = x['thumbnail']
                if not item.get('published_at') and (item['date'], item['time']) == (
                    x['date'],
                    x['time'],
                ):
                    item['published_at'] = x['published_at']
                if item.get('hold', {}).get('reason') == 'tag_unverified':
                    item.pop('hold')
            else:
                by_key[key] = queue[url] = x
                stats['new'] += 1
    if stats['files']:
        state['queue'] = list(queue.values())
        state['reader_import_hashes'] = sorted(processed)
        state['reader_last_import'] = imported_at
        data['debut_stats'].update(
            queued=len(queue), reader_import=stats, reader_last_import=imported_at
        )
    return stats


def main():
    today = dt.datetime.now(JST).date().isoformat()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    data = json.loads(PATH.read_text())
    cfg = json.loads((ROOT / 'engine/config.json').read_text())
    exclude = set(cfg.get('allowed_ids', [])) | set(cfg.get('exclude', []))
    files = sorted((ROOT / 'engine/debut_imports').glob('*.json'), key=lambda p: p.name, reverse=True)[
        :100
    ]
    supplied = os.environ.get('ORIGIN_READER_JSON', '').strip()
    if supplied:
        raw = supplied.encode('utf-8')
        # Manual inputs are limited to one exact-tag snapshot, never executed as code.
        if len(raw) > 200000:
            raise SystemExit('Reader JSON exceeds 200 KB')
        try:
            snapshot(json.loads(raw))
        except (ValueError, OverflowError, RecursionError):
            raise SystemExit('Invalid reader JSON')
        sources = [raw]
    else:
        sources = []
    sources.extend(p.read_bytes() for p in files if p.stat().st_size <= 500000)
    stats = merge_exports(state, data, sources, today, exclude)
    if stats['files']:
        save(STATE, state)
        save(PATH, data)
    print('READER IMPORT', json.dumps(stats, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
