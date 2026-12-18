import json
import importlib
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch


class SubmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        connect = sqlite3.connect
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as folder:
            with patch.dict(os.environ, {'GEMINI_API_KEY': '', 'ENABLE_LEGACY_APP': '', 'ENABLE_DEBUG_ROUTES': ''}), patch('sqlite3.connect', side_effect=lambda _: connect(str(Path(folder) / 'test.db'))):
                cls.module = importlib.import_module('app')

    def setUp(self):
        payload = json.loads((Path(__file__).parent / 'data/submission_news.json').read_text(encoding='utf-8'))
        loader = patch('submission.load_home_feed', return_value=payload)
        loader.start()
        self.addCleanup(loader.stop)

    def test_pages_render_without_api_calls(self):
        with patch('requests.get', side_effect=AssertionError('External request')), patch.object(self.module, 'summarize_batch', side_effect=AssertionError('AI request')):
            client = self.module.app.test_client()
            for route in ('/', '/play', '/about', '/articles'):
                response = client.get(route)
                self.assertEqual(response.status_code, 200)
            page = client.get('/').get_data(as_text=True)
            self.assertEqual(page.count('<article '), 14)
            self.assertIn('2026-10-29', page)
            self.assertNotIn('data-kind="relations"', page)
            self.assertNotIn('このプレビューでは未作成です', page)
            self.assertNotIn('amd-img/default.jpg', page)
            self.assertNotIn('>詳しく</button>', page)
            self.assertIn('detail-sheet', page)
            self.assertIn('振り返り', page)
            self.assertIn('一覧で読む', page)
            self.assertNotIn('ニュースの背景', page)
            self.assertIn('ResizeObserver', page)
            self.assertIn('data-story-feed', page)
            self.assertIn('data-layout="immersive"', page)
            self.assertNotIn('story-motion-control', page)
            self.assertNotIn('切替アニメ', page)
            self.assertIn('vertical_feed.js', page)
            self.assertIn('immersive-20261030-2', page)
            script_response = client.get('/static/vertical_feed.js')
            self.assertEqual(script_response.status_code, 200)
            script_response.close()
            self.assertIn('class="headline-detail-open"', page)
            self.assertNotIn('背景ガイド', page)
            self.assertNotIn('<button type="button" data-kind="description"', page)
            listing = client.get('/articles').get_data(as_text=True)
            self.assertIn('縦型で読む', listing)
            self.assertEqual(listing.count('class="card"'), 12)
            self.assertIn('sidebar-content', listing)
            self.assertIn('onclick="toggleComments(', listing)
            self.assertNotIn('配信元の説明', listing)

    def test_debug_and_legacy_routes_are_closed(self):
        client = self.module.app.test_client()
        for route in ('/debug-summary', '/debug-news', '/legacy'):
            self.assertEqual(client.get(route).status_code, 404)
        self.assertEqual(client.post('/api/comment', json={}).status_code, 400)

    def test_automatic_acronym_preview_renders_answer_source_without_photo(self):
        from test_acronym_quizzes import AutomaticAcronymTests, ARTICLE, NOW
        from wikidata_notes import notes_for_article
        payload, _, _ = AutomaticAcronymTests().resolve()
        notes = notes_for_article(ARTICLE, payload['wikidata'], NOW)
        feed = {'captured_at': '2026-11-08', 'articles': [dict(ARTICLE,
            url='https://example.org/test', image='https://example.org/photo.jpg')]}
        with patch('submission.load_home_feed', return_value=feed), patch('wikidata_notes.notes_for_article', return_value=notes), patch('requests.get', side_effect=AssertionError('External request')):
            response = self.module.app.test_client().get('/preview/acronyms')
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn('自動略語クイズの動作確認', page)
        self.assertIn('oldid=123', page)
        self.assertNotIn('<img src="https://example.org/photo.jpg"', page)

    def test_about_returns_to_originating_view(self):
        client = self.module.app.test_client()
        listing = client.get('/articles').get_data(as_text=True)
        self.assertIn('/about?from=list', listing)
        self.assertIn('href="/articles">記事一覧に戻る', client.get('/about?from=list').get_data(as_text=True))
        self.assertIn('href="/">ニュースに戻る', client.get('/about').get_data(as_text=True))

    def test_separated_feed_preview_keeps_interactions(self):
        client = self.module.app.test_client()
        page = client.get('/preview/feed').get_data(as_text=True)
        self.assertIn('immersive_feed.css', page)
        self.assertIn('detail-sheet', page)
        self.assertIn('inline-quiz', page)
        self.assertEqual(page.count('<article '), 14)
        for route in ('/', '/play'):
            homepage = client.get(route).get_data(as_text=True)
            self.assertIn('immersive_feed.css', homepage)
            self.assertIn('detail-sheet', homepage)
            self.assertIn('inline-quiz', homepage)
            self.assertIn('href="/" aria-label="Global Brief ホーム"', homepage)
