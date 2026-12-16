import unittest
from history_quizzes import history_quiz_for_article
from article_presentation import prepare_article

TEXT='1965年：南ベトナムのグエン・カオ・キ首相が来韓1991年：盧泰愚大統領が朝鮮半島の非核化を宣言1995年：国連安全保障理事会の非常任理事国に初選出2001年：大統領が会談の'
ARTICLE=dict(title='今日の歴史（11月8日）(聯合ニュース)',description=TEXT,url='https://example.org/history',image='')
class HistoryTests(unittest.TestCase):
 def test_bounded_completed_events_only(self):
  q=history_quiz_for_article(ARTICLE)
  self.assertIsNotNone(q)
  # Answer is the event content; the year is only a hint in the question.
  self.assertEqual(set(q['options']),{'南ベトナムのグエン・カオ・キ首相が来韓','盧泰愚大統領が朝鮮半島の非核化を宣言','国連安全保障理事会の非常任理事国に初選出'})
  self.assertIn(q['options'][q['answer']],q['evidence'])
  self.assertIn(q['evidence'],TEXT)
  self.assertNotIn('2001',q['question'])
  self.assertRegex(q['question'],r'^\d{4}年11月8日に起きた出来事はどれ？$')
  self.assertTrue(q['evidence'].startswith(q['question'][:4]+'年：'))
  self.assertEqual(q,history_quiz_for_article(ARTICLE))
 def test_unfinished_ambiguous_future_and_unstructured_hidden(self):
  # An ambiguous entry is excluded, but the remaining chronology still quizzes.
  q=history_quiz_for_article(dict(ARTICLE,description=TEXT.replace('初選出','会議に出')))
  self.assertIsNotNone(q); self.assertNotIn('会議に出',q['question']+str(q['options']))
  q=history_quiz_for_article(dict(ARTICLE,description=TEXT.replace('初選出','選出された見込み')))
  self.assertIsNotNone(q); self.assertNotIn('見込み',q['question']+str(q['options']))
  q=history_quiz_for_article(dict(ARTICLE,description=TEXT.replace('1995年','2995年')))
  self.assertIsNotNone(q); self.assertNotIn('2995',q['question']+str(q['options']))
  q=history_quiz_for_article(dict(ARTICLE,description=TEXT.replace('初選出','選出。別の事実を発表')))
  self.assertIsNotNone(q); self.assertNotIn('別の事実',q['question']+str(q['options']))
  for text in [TEXT.replace('1995年','1991年'),'説明：'+TEXT, TEXT.replace('来韓','来韓<script>')]:
   self.assertIsNone(history_quiz_for_article(dict(ARTICLE,description=text)),text)
  self.assertIsNone(history_quiz_for_article(dict(ARTICLE,title='今日の国際ニュース')))
  self.assertIsNone(history_quiz_for_article(dict(ARTICLE,url='javascript:alert(1)')))
 def test_same_event_at_multiple_years_hidden(self):
  text='1965年：首相がその国に来韓1991年：首相がその国に来韓1995年：首相がその国に来韓'
  self.assertIsNone(history_quiz_for_article(dict(ARTICLE,description=text)))
 def test_events_without_person_or_role(self):
  text='1919年：満州で抗日武装独立運動団体の義烈団結成1938年：日本が朝鮮で経済警察制度を実施1966年：慶北線（慶尚北道・栄州―同・醴泉）鉄道が開通2001年：第6回南北閣僚級会談を金剛山旅館で開催'
  q=history_quiz_for_article(dict(ARTICLE,title='今日の歴史（11月9日）',description=text))
  self.assertEqual(len(q['options']),3)
  self.assertTrue(all(not o.endswith('年') or '年' not in o[-2:] for o in q['options']))
  self.assertIn(q['options'][q['answer']],q['evidence'])
  self.assertIn(q['evidence'],text)
  self.assertRegex(q['question'],r'^\d{4}年11月9日に起きた出来事はどれ？$')
  self.assertTrue(q['evidence'].startswith(q['question'][:4]+'年：'))
  self.assertIsNone(history_quiz_for_article(dict(ARTICLE,description='1919年：新たな出来事を発表1938年：重要な発表を承認1966年：関係者との会合を開催。')))
 def test_two_complete_entries_with_truncated_tail(self):
  text='1950年：国民防衛設置法を公布1977年：国会が12カイリ領海法を可決1982年：服役中の金'
  q=history_quiz_for_article(dict(ARTICLE,title='今日の歴史（12月16日）',description=text))
  self.assertIsNotNone(q)
  self.assertEqual(set(q['options']),{'国民防衛設置法を公布','国会が12カイリ領海法を可決'})
  self.assertRegex(q['question'],r'^\d{4}年12月16日に起きた出来事はどれ？$')
  self.assertTrue(q['evidence'].startswith(q['question'][:4]+'年：'+q['options'][q['answer']]))
 def test_integration_does_not_change_source_or_photo(self):
  a=dict(ARTICLE,image='https://example.org/photo.jpg')
  item=prepare_article(a)
  self.assertEqual(item['term_quiz']['kind'],'history')
  self.assertEqual(item['description'],TEXT)
  self.assertEqual(item['image'],a['image'])

if __name__=='__main__':unittest.main()
