"""Check for earlier public posts using only identity and publication time."""

from collect import ARTICLE
from snapshots import article_key, instant


def index_articles(articles):
    """Reuse the Comment Reader creatorArticles / fetchCreatorArticlesLive fields.

    Group by the author in the canonical URL. A conflicting key cannot witness
    another post, and the first listed article does not prove absence.
    """
    by_key = {}
    conflicts = set()
    for row in articles:
        if not isinstance(row, dict):
            continue
        url = row.get('url')
        match = isinstance(url, str) and ARTICLE.fullmatch(url)
        if not match or row.get('key') != match[2]:
            continue
        try:
            published = instant(row.get('publishedAt'))
        except (ValueError, OverflowError):
            continue
        key = match[2]
        entry = (match[1], url, published)
        if by_key.setdefault(key, entry) != entry:
            conflicts.add(key)

    grouped = {}
    for key, (author, url, published) in by_key.items():
        if key not in conflicts:
            grouped.setdefault(author, []).append((published, url))
    previous = {}
    for posts in grouped.values():
        earlier = current = None
        for published, url in sorted(posts):
            if current and current[0] < published:
                earlier = current
            if earlier:
                previous[url, published] = dict(url=earlier[1], publishAt=earlier[0])
            current = (published, url)
    return previous


def previous_status(verdict):
    """False is limited to the matching, non-truncated creator RSS sample."""
    if verdict in ('older_post', 'local_older'):
        return True
    if verdict in ('single_match', 'oldest_match'):
        return False
    return None


def earlier_observation(seen, item):
    old = seen.get(item['id'])
    author = old and ARTICLE.fullmatch(old['url'])
    if not author or author[1] != item['id'] or author[2] == article_key(item['url']):
        return False
    # The legacy queue records minutes. Do not invent seconds to break a tie.
    if old.get('minute_only') or not item.get('published_at'):
        return old['stamp'][:16] < item['date'] + 'T' + item['time']
    return old['stamp'] < item['published_at']
