"""Discover newcomers forward from 2026-12-05; no historical search API."""

import datetime as dt
import email.utils
import json
import os
import re
import urllib.parse as p
import xml.etree.ElementTree as ET
from collections import Counter
from http.client import HTTPException

import contest
from daily import ARTICLE, JST, ROOT, Halt, delayed, fetch, get, parse_date, rules_for
from previous import earlier_observation as known_older, previous_status
from snapshots import TAG, article_key, image_url, measure, snapshot
from sync import metadata

PATH = ROOT / 'site/data/catalog.json'
STATE = ROOT / 'engine/debut_state.json'
START = '2026-12-05'
TAGS = (TAG,)
RSS_MAX = 25
DAILY_LIMIT = 24
V2_START = '2026-12-12'
FIRST = re.compile(r'はじめての\s*note|初めての\s*note|初投稿|noteデビュー|note初投稿', re.I)
RESTART = re.compile(
    r'再開|復帰|出戻り|再投稿|再スタート|再出発|リスタート|(?:[2-9２-９]|[1-9][0-9])\s*(?:回目|本目|記事目)|(?:二|三|四|五)回目'
)


def intro(title, tags):
    return bool('はじめてのnote' in tags and not RESTART.search(title))


def timestamp(value):
    try:
        d = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        d = email.utils.parsedate_to_datetime(value)
    if d.tzinfo is None:
        d = d.replace(tzinfo=JST)
    return d.astimezone(JST).isoformat(timespec='seconds')


def rss_items(raw):
    root = ET.fromstring(raw)
    if root.tag != 'rss':
        raise ValueError('invalid RSS')
    items = root.findall('./channel/item')
    rows = []
    for item in items:
        url = (item.findtext('link') or '').split('?')[0].rstrip('/')
        match = ARTICLE.fullmatch(url)
        if not match:
            continue
        try:
            stamp = timestamp(item.findtext('pubDate') or '')
            day, clock = parse_date(stamp)
        except (ValueError, TypeError, AttributeError, OverflowError):
            continue
        thumb = item.find('{http://search.yahoo.com/mrss/}thumbnail')
        thumb_url = (thumb.text or thumb.get('url')) if thumb is not None else None
        rows.append(
            dict(
                id=match[1],
                url=url,
                date=day,
                time=clock,
                published_at=stamp,
                title=(item.findtext('title') or '')[:500],
                name=(
                    item.findtext('{https://note.com}creatorName')
                    or item.findtext('{http://purl.org/dc/elements/1.1/}creator')
                    or match[1]
                )[:150],
                thumbnail=image_url(thumb_url.strip() if isinstance(thumb_url, str) else None),
                feed_count=len(items),
            )
        )
    return rows


def stamp(r):
    return r.get('published_at') or r['date'] + 'T' + r['time'] + ':00+09:00'


def first_rss(rows, x):
    if not rows or any(r['id'] != x['id'] for r in rows):
        return 'unavailable'
    match = [r for r in rows if r['url'] == x['url']]
    if not match:
        return 'missing_article'
    if len(match) > 1:
        return 'incomplete_feed'
    actual = match[0]
    if actual['date'] != x['date'] or actual['time'] != x['time']:
        return 'time_mismatch'
    if x.get('published_at') and stamp(x) != stamp(actual):
        return 'time_mismatch'
    if any(stamp(r) < stamp(actual) for r in rows):
        return 'older_post'
    if any(r['url'] != actual['url'] and stamp(r) == stamp(actual) for r in rows):
        return 'ambiguous_time'
    count = max(r.get('feed_count', len(rows)) for r in rows)
    if count != len(rows) or len({r['url'] for r in rows}) != len(rows):
        return 'incomplete_feed'
    if count >= RSS_MAX:
        return 'full_feed'
    return 'single_match' if len(rows) == 1 else 'oldest_match'


def rss_record(rows, x, today):
    verdict = first_rss(rows, x)
    if verdict not in ('single_match', 'oldest_match'):
        return verdict, None
    r = next(r for r in rows if r['url'] == x['url'])
    tags = x.get('tags', [])
    if not START <= r['date'] <= today or not intro(r['title'], tags):
        return 'title_mismatch', None
    if not r['title'].strip():
        return 'incomplete_feed', None
    if not (x.get('trusted_tag') or x.get('reader_reported')):
        return 'tag_unverified', None
    sources = tag_sources(x)
    if contest.SOURCE in sources:
        label, source = '公開お題ページの新着一覧', 'contest_new_and_creator_rss'
    elif x.get('trusted_tag'):
        label, source = '公式タグRSS', 'tag_and_creator_rss'
    else:
        label, source = 'リーダーのタグ検索結果（提供データ）', 'reader_export_and_creator_rss'
    return verdict, dict(
        id=r['id'],
        name=r['name'],
        date=r['date'],
        time=r['time'],
        published_at=stamp(r),
        title=r['title'],
        url=r['url'],
        thumbnail=r.get('thumbnail') or x.get('thumbnail'),
        status='rss_single' if verdict == 'single_match' else 'rss_oldest',
        royal=False,
        source=source,
        tags=[TAG],
        tag_sources=sources,
        creator_rss_count=len(rows),
        has_previous=previous_status(verdict),
        evidence=f'{label}と本人の公開RSS {len(rows)}件の最古記事が一致。全履歴や削除・非公開記事は確認不可。',
        added=today,
        checked=today,
    )


def tag_sources(item):
    sources = set(item.get('reader_sources', []))
    if item.get('reader_reported') and not sources:
        sources.add('swipe_reader')
    if item.get('trusted_tag'):
        sources.update(item.get('official_sources', ['tag_rss']))
    return sorted(sources)


def observe(seen, r, today):
    old = seen.get(r['id'])
    if (
        not old
        or stamp(r) < old['stamp']
        or (old.get('minute_only') and old['url'] == r['url'] and r.get('published_at'))
    ):
        entry = dict(stamp=stamp(r), url=r['url'], seen=today)
        if not r.get('published_at'):
            entry['minute_only'] = True
        seen[r['id']] = entry
    elif old['url'] == r['url']:
        old['seen'] = today


def index_queue(seen, queue, today):
    """Older trusted tag captures may predate the observation cache."""
    for item in queue.values():
        if item.get('trusted_tag') and seen.get(item['id'], {}).get('url') != item['url']:
            observe(seen, item, today)


def capture(rows, tag, today, oldest, exclude, accepted, done, queue, seen, stats, source='tag_rss'):
    if tag not in TAGS:
        return
    for x in rows:
        if x['id'] not in exclude and x['date'] <= today:
            observe(seen, x, today)
    keys = {article_key(url): url for url in queue}
    completed = {article_key(url) for url in done}
    for x in rows:
        key = article_key(x['url'])
        if (
            x['id'] in exclude
            or x['id'] in accepted
            or key in completed
            or not oldest <= x['date'] <= today
            or not intro(x['title'], [tag])
        ):
            continue
        if known_older(seen, x):
            queue.pop(x['url'], None)
            done.add(x['url'])
            completed.add(key)
            stats['local_older'] += 1
            continue
        old_url = keys.get(key)
        if old_url and old_url != x['url']:
            # The official URL wins over an old alias or an unverified import.
            queue.pop(old_url, None)
        keys[key] = x['url']
        item = queue.setdefault(x['url'], {**x, 'tags': []})
        # Official feed supplies trusted tag evidence and metadata for old queue entries.
        if item.get('hold', {}).get('reason') in ('reported_older', 'tag_unverified') or (
            item.get('published_at') and item['published_at'] != x.get('published_at')
        ):
            item.pop('hold', None)
        item.pop('reported_previous', None)
        official = set(item.get('official_sources', ['tag_rss'] if item.get('trusted_tag') else []))
        official.add(source)
        item.update(x, tags=[tag], trusted_tag=True, official_sources=sorted(official))
        stats['captured'] += 1


def scheduled_tags(hour, bootstrap=False):
    return TAGS


def article(page, x, today):
    m = metadata(page).meta
    published = m.get('article:published_time') or m.get('datePublished')
    if not published:
        vals = set(re.findall(r'"datePublished"\s*:\s*"([^"]+)"', page))
        if len(vals) == 1:
            published = vals.pop()
    if not published:
        return None
    try:
        day, clock = parse_date(published)
    except (ValueError, TypeError):
        return None
    title = m.get('og:title', '')
    title = title.rsplit('｜', 1)[0] if '｜' in title else title
    tags = x.get('tags', [])
    if not title or not intro(title, tags) or day != x['date'] or not START <= day <= today:
        return None
    strong = bool(FIRST.search(title) or 'はじめてのnote' in tags)
    return dict(
        id=x['id'],
        name=x['name'],
        date=day,
        time=clock,
        title=title,
        url=x['url'],
        thumbnail=image_url(m.get('og:image')),
        status='rss_single',
        royal=False,
        source='tag_and_creator_rss',
        tags=tags,
        evidence=('初投稿の表現・タグ' if strong else '自己紹介タグ・タイトル')
        + 'と公開日時・本人RSSの唯一の記事が一致。削除・非公開記事やRSSの収録制限は確認不可。',
        added=today,
        checked=today,
    )


def candidates(source, items, today):
    result = {}
    for row in items:
        published = row['publishAt']
        day, clock = parse_date(published)
        if not START <= day <= today or not intro(row['name'], [TAG]):
            continue
        candidate = result.setdefault(
            article_key(row['url']),
            dict(
                id=row['urlname'],
                url=row['url'],
                date=day,
                time=clock,
                published_at=published,
                title=row['name'],
                name=row['nickname'],
                tags=[TAG],
                thumbnail=row['thumbnail'],
                reader_reported=True,
                reader_sources=[source],
            ),
        )
        if (
            row.get('previousArticle')
            and candidate['url'] == row['url']
            and candidate['published_at'] == published
        ):
            candidate['reported_previous'] = row['previousArticle']
    return list(result.values())


def reader_items(payload, today):
    try:
        source, _, items = snapshot(payload)
    except (ValueError, OverflowError):
        return []
    return candidates(source, items, today)


def slot_key(now):
    return now.date().isoformat() + '-' + str(now.hour) + '-' + str(now.minute // 30)


def save(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def verification_order(queue, now):
    """Only the oldest pending article per author competes for the hourly slot."""
    today = now.date().isoformat()
    first = {}
    for item in queue.values():
        if not tag_sources(item):
            item.setdefault('hold', dict(reason='tag_unverified', since=today))
            continue
        if item.get('reported_previous') and not item.get('trusted_tag'):
            # Supplied lists are hints only. Never move these URLs to done.
            item.setdefault('hold', dict(reason='reported_older', since=today))
            continue
        hold = item.get('hold')
        if hold and (not hold.get('retry_on') or hold['retry_on'] > today):
            continue
        current = first.get(item['id'])
        if current is None or stamp(item) < stamp(current):
            first[item['id']] = item
    order = sorted(first.values(), key=lambda x: (stamp(x), x['url']), reverse=not bool(now.hour % 2))
    order.sort(key=lambda x: (not x.get('reader_reported'), not bool(FIRST.search(x['title']))))
    return order


def hold_candidate(item, reason, tries, now):
    url = item['url']
    tries[url] = tries.get(url, 0) + 1
    item['hold'] = dict(reason=reason, since=now.isoformat(timespec='seconds'))
    if tries[url] == 1 and reason in (
        'unavailable',
        'missing_article',
        'incomplete_feed',
        'request_failed',
    ):
        item['hold']['retry_on'] = (now.date() + dt.timedelta(days=1)).isoformat()


def main(checkpoint=None):
    now = dt.datetime.now(JST)
    today = now.date().isoformat()
    slot = slot_key(now)
    data = json.loads(PATH.read_text())
    cfg = json.loads((ROOT / 'engine/config.json').read_text())
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if delayed(data, now):
        return
    v2 = state.get('engine_version') == 3
    if v2 and state.get('last_slot') == slot:
        print('Debut already ran this half-hour; no requests.')
        return
    if state.get('last_day') == today and state.get('halted'):
        print('Debut access halted for today; no requests.')
        return
    daily = data.get('daily', {})
    if daily.get('last_day') == today and daily.get('stopped'):
        print('Daily access halted for today; no requests.')
        return
    spent = state.get('daily_attempts', 0) if state.get('last_day') == today else 0
    # Honor the old daily cap on migration day. Thereafter one RSS request per
    # verification permits 24 checks, no greater than the former 12x2 requests.
    cap = 12 if today <= V2_START else DAILY_LIMIT
    budget = max(0, min(1, cap - spent)) if now.minute >= 30 else 0
    exclude = set(cfg.get('allowed_ids', [])) | set(cfg.get('exclude', []))
    rows = {
        r['id']: r
        for r in data.get('debuts', [])
        if r['id'] not in exclude and r['date'] >= START and 'はじめてのnote' in r.get('tags', [])
    }
    exclude.update(r['id'] for r in data.get('sync_candidates', []))
    queue = {}
    for item in state.get('queue', []):
        match = ARTICLE.fullmatch(item['url'])
        if (
            match
            and match[1] == item['id']
            and item['id'] not in exclude
            and item['id'] not in rows
            and START <= item['date'] <= today
            and TAG in item.get('tags', [])
        ):
            queue[item['url']] = item
    seen = state.get('observed', {})
    done = set(state.get('done', []))
    tries = state.get('tries', {})
    before = len(rows)
    stats = Counter()
    errors = []
    stopped = False
    oldest = max(START, str(now.date() - dt.timedelta(days=7)))
    feed_ranges = {k: v for k, v in state.get('feed_ranges', {}).items() if k in TAGS}
    # Exports are imported once by reader_import.py before this phase.
    # Keep the existing 14-day backlog, including holds.
    expiry = max(START, str(now.date() - dt.timedelta(days=14)))
    expired = [url for url, x in queue.items() if x['date'] < expiry]
    for url in expired:
        queue.pop(url, None)
    stats['expired'] = len(expired)
    index_queue(seen, queue, today)
    print('DEBUT capture phase', slot, flush=True)
    try:
        rules = rules_for(fetch('https://note.com/robots.txt', 200_000).decode().splitlines())
        if not rules:
            raise Halt('robots rules unavailable')
        # Production selects the public list. Local runs opt in explicitly.
        enabled = os.getenv('ORIGIN_PUBLIC_NEW_ALLOWED') == 'true'
        if not enabled or (state.get('contest_retry_on') and today >= state['contest_retry_on']):
            state.pop('contest_suspended', None)
            state.pop('contest_retry_on', None)
        source = contest.SOURCE if enabled and not state.get('contest_suspended') else 'tag_rss'
        for tag in scheduled_tags(now.hour, not v2):
            try:
                if source == contest.SOURCE:
                    items = contest.contest_items(get(contest.URL, rules))
                    stats['contest_ok'] += 1
                else:
                    items = rss_items(
                        get('https://note.com/hashtag/' + p.quote(tag, safe='') + '/rss', rules)
                    )
                    if not items or len(items) != items[0]['feed_count']:
                        raise ValueError('empty or partial tag RSS')
                    stats['rss_ok'] += 1
                stats['feed_items'] += len(items)
                feed_ranges[tag] = measure(state, source, items, now.isoformat(timespec='seconds'))
                feed_ranges[tag]['images'] = sum(bool(r.get('thumbnail')) for r in items)
                capture(items, tag, today, oldest, exclude, rows, done, queue, seen, stats, source)
            except Halt:
                raise
            except (OSError, ValueError, ET.ParseError, OverflowError, HTTPException) as e:
                if source == contest.SOURCE:
                    state['contest_suspended'] = True
                    # Only transport failures recover automatically. A changed list
                    # format requires an explicit review before resuming this source.
                    if isinstance(e, (OSError, HTTPException)):
                        state['contest_retry_on'] = str(now.date() + dt.timedelta(days=1))
                stats['capture_failed'] += 1
                errors.append(source + ' ' + type(e).__name__)
        # First persist captured leads. Verification is separate and cannot erase discovery progress.
        for url, x in list(queue.items()):
            if known_older(seen, x):
                done.add(url)
                queue.pop(url)
                stats['local_older'] += 1
        order = verification_order(queue, now)
        tries = {url: n for url, n in tries.items() if url in queue}
        state.update(
            engine_version=3,
            last_day=today,
            last_slot=slot,
            daily_attempts=spent,
            halted=False,
            queue=list(queue.values()),
            done=sorted(done),
            tries=tries,
            observed=seen,
            feed_ranges=feed_ranges,
        )
        save(STATE, state)
        print('DEBUT capture saved', len(queue), 'local excluded', stats['local_older'], flush=True)
        print('DEBUT verify phase budget', budget, flush=True)
        for x in order[:budget]:
            url = x['url']
            id = x['id']
            if id in rows:
                done.add(url)
                queue.pop(url, None)
                continue
            stats['attempts'] += 1
            # Reserve attempt before network request so a crash cannot reset daily budget.
            state.update(daily_attempts=spent + stats['attempts'], halted=True)
            save(STATE, state)
            if checkpoint:
                checkpoint()
            try:
                author = rss_items(get('https://note.com/' + id + '/rss', rules))
                verdict, r = rss_record(author, x, today)
            except Halt:
                raise
            except (OSError, ValueError, ET.ParseError, OverflowError, HTTPException) as e:
                verdict, r = 'request_failed', None
                errors.append('candidate ' + type(e).__name__)
            else:
                for entry in author:
                    if entry['id'] == id:
                        observe(seen, entry, today)
            stats[verdict] += 1
            if r:
                r['checked_at'] = dt.datetime.now(JST).isoformat(timespec='seconds')
                rows[id] = r
                stats['accepted'] += 1
                if r['thumbnail']:
                    stats['thumbnails'] += 1
                for other_url, other in list(queue.items()):
                    if other['id'] == id:
                        queue.pop(other_url)
                        tries.pop(other_url, None)
            if r or verdict in ('older_post', 'title_mismatch'):
                done.add(url)
                queue.pop(url, None)
                tries.pop(url, None)
            else:
                hold_candidate(x, verdict, tries, now)
    except Halt as e:
        if e.retry_after:
            data['note_retry_after'] = e.retry_after
        stopped = True
        errors.append(str(e)[:120])
    except (OSError, ValueError, HTTPException) as e:
        stopped = True
        errors.append(type(e).__name__)
    holds = Counter(x['hold']['reason'] for x in queue.values() if x.get('hold'))
    # A later contrary observation is for review only, not automatic deletion.
    state['review_older'] = [r['id'] for r in rows.values() if known_older(seen, r)]
    data['debut_schema'] = 1
    data['debuts'] = sorted(rows.values(), key=lambda r: (stamp(r), r['id']), reverse=True)
    import_stats = {
        k: v
        for k, v in data.get('debut_stats', {}).items()
        if k in ('reader_import', 'reader_last_import', 'reader_windows')
    }
    data['debut_stats'] = dict(
        engine_version=3,
        start=START,
        window_start=oldest,
        updated=now.isoformat(timespec='minutes'),
        total=len(rows),
        added=len(rows) - before,
        queued=len(queue),
        held=sum(holds.values()),
        hold_reasons=dict(holds),
        daily_attempts=spent + stats['attempts'],
        daily_limit=cap,
        stopped=stopped,
        contest_suspended=bool(state.get('contest_suspended')),
        errors=errors[:8],
        feed_ranges=feed_ranges,
        observed_creators=len(seen),
        **dict(stats),
        **import_stats,
    )
    state.update(
        engine_version=3,
        last_day=today,
        last_slot=slot,
        daily_attempts=spent + stats['attempts'],
        halted=stopped,
        queue=list(queue.values()),
        done=sorted(done),
        tries=tries,
        observed=seen,
        feed_ranges=feed_ranges,
    )
    for path, obj in [(PATH, data), (STATE, state)]:
        save(path, obj)
    if stopped or stats['capture_failed']:
        print('::warning::Discovery stopped or incomplete. Check DEBUT RESULTS before resuming.', flush=True)
    print('DEBUT RESULTS', json.dumps(data['debut_stats'], ensure_ascii=False), flush=True)


if __name__ == '__main__':
    import argparse
    import subprocess

    parser = argparse.ArgumentParser()
    parser.add_argument(
        '--checkpoint', action='store_true', help='Persist the reservation in the main workflow'
    )
    args = parser.parse_args()

    def persist():
        subprocess.run(
            ['bash', '.github/save-origin.sh', 'Reserve bounded creator RSS check'], cwd=ROOT, check=True
        )

    main(persist if args.checkpoint else None)
