"""Latest archived articles for the public feed, with an offline submission fallback."""
import json
import hashlib
import re
from contextlib import closing
from pathlib import Path
from archive_store import sync_public_archive
from news_archive import seed_archive, read_archive, count_archive, connect

PAGE_SIZE = 20


def _fallback():
    return json.loads((Path(__file__).parent / 'data/submission_news.json').read_text(encoding='utf-8'))


def _live_rows(offset, limit):
    seed_archive()
    status = sync_public_archive()
    rows = read_archive(limit=limit, offset=offset)
    total = count_archive()
    return rows, status, total


def _is_demo(rows, seed):
    # Keep the complete, reviewable demo when no new ingestion has ever succeeded.
    return not any(a.get('published_at') or a['url'] not in seed for a in rows)


def load_home_feed(article_id=''):
    fallback = _fallback()
    seed = {a['url']: a for a in fallback['articles']}
    rows, status, total = _live_rows(0, PAGE_SIZE)
    if article_id:
        if not re.fullmatch(r'[a-f0-9]{32}', article_id):
            return dict(fallback, requested_not_found=True)
        with closing(connect()) as db:
            target = next((dict(row) for row in db.execute('SELECT * FROM archive_articles')
                           if hashlib.md5(row['url'].encode()).hexdigest() == article_id), None)
        if target:
            rows = [target] + [row for row in read_archive(limit=PAGE_SIZE - 1)
                               if row['url'] != target['url']]
            total = max(total, len(rows))
        else:
            target = next((a for a in fallback['articles'] if hashlib.md5(a['url'].encode()).hexdigest() == article_id), None)
            if not target:
                return dict(fallback, requested_not_found=True)
            return dict(fallback, articles=[target] + [a for a in fallback['articles'] if a['url'] != target['url']],
                        live_archive=False, total=len(fallback['articles']), has_more=False)
    if not article_id and _is_demo(rows, seed):
        return dict(fallback, live_archive=False, total=len(fallback['articles']), has_more=False)
    articles = []
    for row in rows[:PAGE_SIZE]:
        item = dict(row)
        item['image'] = item.get('image') or seed.get(item['url'], {}).get('image') or ''
        articles.append(item)
    return dict(articles=articles, captured_at=(status.get('updated_at') or articles[0]['first_seen'])[:10],
                live_archive=True, archive_status=status, total=total,
                has_more=total > len(articles))


def load_feed_page(offset=0, limit=PAGE_SIZE):
    """One page of older archived articles for infinite scroll.

    Returns dict(articles, total, has_more, live_archive). Rendering a page
    never calls news or AI APIs; it only reads the local archive snapshot.
    """
    offset = max(0, int(offset))
    limit = max(1, min(int(limit), PAGE_SIZE))
    fallback = _fallback()
    seed = {a['url']: a for a in fallback['articles']}
    rows, status, total = _live_rows(offset, limit)
    if offset == 0 and _is_demo(rows, seed):
        articles = fallback['articles'][:limit]
        return dict(articles=articles, total=len(fallback['articles']),
                    has_more=len(fallback['articles']) > len(articles), live_archive=False)
    if _is_demo(read_archive(limit=PAGE_SIZE), seed):
        # Demo mode: paginate over the bundled sample instead of the archive.
        articles = fallback['articles'][offset:offset + limit]
        return dict(articles=articles, total=len(fallback['articles']),
                    has_more=offset + len(articles) < len(fallback['articles']),
                    live_archive=False)
    articles = []
    for row in rows:
        item = dict(row)
        item['image'] = item.get('image') or seed.get(item['url'], {}).get('image') or ''
        articles.append(item)
    return dict(articles=articles, total=total,
                has_more=offset + len(articles) < total, live_archive=True)
