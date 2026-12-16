import unittest

from recall_cards import build_feed_items


def articles(count):
    return [dict(title=f'ニュース{index}の見出しです', display_title=f'ニュース{index}の見出しです',
                 source='テスト通信',
                 detail_points=[f'ニュース{index}では重要な出来事が起きたと報じられた。']) for index in range(1, count + 1)]


class RecallCardsTest(unittest.TestCase):
    def test_recall_card_after_every_five_articles(self):
        items = build_feed_items(articles(12))
        recalls = [item for item in items if item.get('recall')]
        self.assertEqual([card['after'] for card in recalls], [5, 10])
        for card in recalls:
            self.assertEqual(len(card['questions']), 3)
            for question in card['questions']:
                self.assertEqual(len(question['options']), 3)
                self.assertIn(question['answer'], range(3))

    def test_no_recall_card_for_short_feed(self):
        items = build_feed_items(articles(4))
        self.assertFalse(any(item.get('recall') for item in items))
        self.assertEqual([item['feed_number'] for item in items], [1, 2, 3, 4])

    def test_answer_position_is_stable(self):
        first = build_feed_items(articles(10))
        second = build_feed_items(articles(10))
        self.assertEqual(first, second)


if __name__ == '__main__':
    unittest.main()
