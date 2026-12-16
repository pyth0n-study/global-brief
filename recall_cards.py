"""Recall cards inserted every five stories.

Rule-based only: questions are built from headlines the reader just passed,
with distractors taken from other headlines in the same feed. No AI, no
external requests, and the correct option position is fixed by a hash so
reloads do not reshuffle answers.
"""
import hashlib

RECALL_EVERY = 5
QUESTIONS_PER_CARD = 3


def _short(title, limit=42):
    title = (title or '').strip()
    return title if len(title) <= limit else title[:limit] + '…'


def _question(article, pool):
    correct = _short(article.get('display_title') or article.get('title'))
    distractors = []
    for other in pool:
        text = _short(other.get('display_title') or other.get('title'))
        if text and text != correct and text not in distractors:
            distractors.append(text)
        if len(distractors) == 2:
            break
    if len(distractors) < 2:
        return None
    digest = hashlib.sha256(correct.encode()).digest()[0]
    answer = digest % 3
    options = distractors[:]
    options.insert(answer, correct)
    return dict(question='さっき見たニュースはどれ？', options=options,
                answer=answer, source=article.get('source', ''))


def build_feed_items(articles, start=0):
    """Return feed entries: article dicts plus recall-card dicts.

    A recall card follows every RECALL_EVERY articles (when at least
    QUESTIONS_PER_CARD questions can be built from the headlines just seen).
    """
    items = []
    for local_index, article in enumerate(articles, start=1):
        index = start + local_index
        article = dict(article, feed_number=index)
        items.append(article)
        if index % RECALL_EVERY == 0:
            recent = articles[local_index - RECALL_EVERY:local_index]
            pool = articles[local_index:] + articles[:local_index - RECALL_EVERY]
            questions = [q for q in (_question(a, pool) for a in recent[-QUESTIONS_PER_CARD:]) if q]
            if len(questions) == QUESTIONS_PER_CARD:
                items.append(dict(recall=True, questions=questions,
                                  after=index, total=start + len(articles)))
    return items
