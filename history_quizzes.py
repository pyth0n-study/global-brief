"""Conservative event-content questions from explicitly delimited chronologies.

The year is given as a hint in the question; the answer is what happened,
never the year itself (nobody remembers bare years outside exams).
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import re
from unicodedata import normalize
from urllib.parse import urlparse

YEAR = re.compile(r'(?<!\d)([12]\d{3})年[：:]')
COMPLETE = re.compile(r'(?:宣言|発表|締結|設立|発足|就任|訪問|来韓|来日|独立|加盟|開幕|開催|初選出|選出|承認|結成|実施|開通|完工|国交樹立|創設|逮捕|潜入|公布|可決|制定|施行|合意|署名|派遣|撤退|解放|占領|侵攻|停戦|終戦|優勝|当選|辞任|解散|死去|誕生|開業|閉鎖|移送|開始|終了|決定|採択|批准|発効|導入|廃止|成立|誕生)(?:した|する|された|される|し)?[。．、]?$')
NAMED_ROLE = re.compile(r'.{2,}(?:首相|大統領|外相)(?:が|は)')
EXPLICIT_EVENT = re.compile(
    r'(?:.{2,}(?:団|党|組合|協会|機構|委員会)(?:を)?結成'
    r'|.{2,}制度を実施|.{2,}鉄道が開通)'
    r'(?:した|された)?[。．]?$'
)


def history_date(title):
    from headline_quizzes import clean_headline
    match = re.fullmatch(r'(?:今日|きょう)の歴史\((\d{1,2}月\d{1,2}日)\)', normalize('NFKC', clean_headline(title)))
    return match[1] if match else None


def history_records(text):
    if len(text) > 5000 or re.search(r'[<>]', text): return []
    markers = list(YEAR.finditer(text))
    if not markers or text[:markers[0].start()].strip(): return []
    counts = Counter(m[1] for m in markers)
    records = []
    current_year = datetime.now(timezone.utc).year
    for i, marker in enumerate(markers):
        year = marker[1]
        end = markers[i+1].start() if i+1 < len(markers) else len(text)
        body = text[marker.end():end].strip()
        if i == len(markers)-1 and not body.endswith(('。', '．')): continue
        if counts[year] != 1 or not 1000 <= int(year) <= current_year: continue
        if not 8 <= len(body) <= 180 or not COMPLETE.search(body): continue
        if re.search(r'[?？…]|\.{3}|疑い|未確認|という説|とされ|予定|見込み|計画|ではない|でない|じゃない|ではなく|否定', body): continue
        # A single bounded entry must contain one event, not several sentences.
        if re.search(r'[。．].', body): continue
        records.append((year, body, text[marker.start():end].strip()))
    return records


def history_cover_for_article(article):
    date = history_date(article.get('title', ''))
    if not date:
        return None
    quiz = article.get('term_quiz') or {}
    if quiz.get('kind') == 'history':
        event = YEAR.sub('', quiz['evidence'], count=1).strip()
        return dict(date=date, event=event, has_quiz=True)
    records = history_records(article.get('description') or '')
    return dict(date=date, event=records[0][1] if records else '', has_quiz=False)


def history_quiz_for_article(article):
    from headline_quizzes import clean_headline
    title = clean_headline(article.get('title', ''))
    date = history_date(title)
    if not date: return None
    url = article.get('url', '')
    if urlparse(url).scheme not in {'https', 'http'} or not urlparse(url).netloc: return None
    text = article.get('description') or ''
    records = history_records(text)
    # The last entry is often truncated in the feed description, so two
    # complete entries are enough: ask which event happened in a given
    # year, with the other years' events (same date) as distractors.
    unique = [r for r in records if sum(other[1] == r[1] for other in records) == 1]
    if len(unique) < 2: return None
    # A named actor or a concrete target makes the event identifiable.
    questions = [r for r in unique if NAMED_ROLE.search(r[1]) or EXPLICIT_EVENT.fullmatch(r[1])]
    if not questions:
        # Daily history must always yield a quiz when the chronology parses;
        # any bounded, unambiguous entry can be asked by its content.
        questions = [r for r in unique if len(r[1]) >= 12 or re.search(r'[0-9ァ-ヺ]', r[1])]
        if not questions: return None
    seed = int(hashlib.sha256((title + text).encode()).hexdigest()[:8], 16)
    year, body, evidence = questions[seed % len(questions)]
    distractors = [r[1] for r in unique if r[1] != body]
    # Deterministic rotation so the same article always shows the same quiz.
    start = seed % len(distractors)
    options = (distractors[start:] + distractors[:start])[:2]
    answer = seed % (len(options) + 1)
    options.insert(answer, body)
    return dict(kind='history', term='歴史クイズ',
                question=f'{year}年{date}に起きた出来事はどれ？',
                options=options, answer=answer, evidence=evidence,
                explanation='説明文の原文：' + evidence, source='記事の出典を確認', url=url)
