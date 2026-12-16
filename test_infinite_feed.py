import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from news_archive import archive_articles
from public_feed import load_feed_page, load_home_feed
from recall_cards import build_feed_items


def rows(count):
    return [dict(title=f'ブラジルの選挙 {i}', description=f'ブラジルの選挙{i}では新しい結果が発表され、関係者が反応を示しました。',
                 source='配信元', url=f'https://example.com/{i}',
                 publishedAt=f'2026-10-{(i % 28) + 1:02} {i % 24:02}:00:00')
            for i in range(count)]


class InfiniteFeedTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(self.folder.cleanup)
        env = patch.dict(os.environ, {'NEWS_ARCHIVE_DB': str(Path(self.folder.name) / 'archive.db')})
        env.start()
        self.addCleanup(env.stop)
        sync = patch('public_feed.sync_public_archive', return_value={'updated_at': '2026-12-16T00:00:00Z'})
        sync.start()
        self.addCleanup(sync.stop)

    def test_pages_continue_into_older_articles_until_exhausted(self):
        archive_articles(rows(45))
        home = load_home_feed()
        self.assertEqual(len(home['articles']), 20)
        self.assertTrue(home['has_more'])
        # Total includes the bundled seed articles archived alongside.
        total = home['total']
        self.assertGreaterEqual(total, 45)
        collected = list(home['articles'])
        offset = len(collected)
        while True:
            page = load_feed_page(offset)
            collected += page['articles']
            offset += len(page['articles'])
            if not page['has_more']:
                break
        self.assertEqual(len(collected), total)
        self.assertEqual(len({a['url'] for a in collected}), total)

    def test_recall_cards_keep_global_numbering_on_appended_pages(self):
        articles = [dict(title=f'見出し{i}', display_title=f'見出し{i}', source='配信元',
                         detail_points=[f'見出し{i}のニュースでは重要な出来事が報じられました。'])
                    for i in range(20)]
        items = build_feed_items(articles, start=20)
        numbers = [i['feed_number'] for i in items if not i.get('recall')]
        self.assertEqual(numbers, list(range(21, 41)))
        recalls = [i for i in items if i.get('recall')]
        self.assertEqual([r['after'] for r in recalls], [25, 30, 35, 40])

    def test_feed_endpoint_returns_fragment_with_pagination_headers(self):
        archive_articles(rows(45))
        from app import app
        client = app.test_client()
        home = client.get('/')
        self.assertEqual(home.status_code, 200)
        self.assertIn('data-feed-has-more="1"', home.get_data(as_text=True))
        self.assertIn('infinite_feed.js', home.get_data(as_text=True))
        page = client.get('/api/feed?offset=20')
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.headers['X-Feed-Loaded'], '40')
        self.assertEqual(page.headers['X-Feed-Has-More'], '1')
        html = page.get_data(as_text=True)
        self.assertIn('detail-21', html)
        self.assertIn('振り返り', html)
        total = int(page.headers['X-Feed-Total'])
        last = client.get(f'/api/feed?offset={total - 5}')
        self.assertEqual(last.headers['X-Feed-Loaded'], str(total))
        self.assertEqual(last.headers['X-Feed-Has-More'], '0')
        self.assertEqual(client.get('/api/feed?offset=-1').status_code, 400)
