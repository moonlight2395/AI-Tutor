"""Finds the sections of the notes that best match a question.

The method is TF-IDF with cosine similarity, written out by hand:
  1. Split the notes into chunks, one per "## " heading.
  2. Turn every chunk into a dictionary {word: weight}.
  3. Turn the question into the same kind of dictionary.
  4. Score each chunk by how much the two dictionaries overlap.
"""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

# Words that appear everywhere and tell us nothing about the topic.
STOPWORDS = set(
    "a an the is are was be do does did how what why when where which who can could "
    "should would i my me you your it its this that these to of in on at and or if "
    "with from by as so not have has please tell explain give help use using work "
    "python code program write make get want need just about also asked".split()
)


@dataclass
class Chunk:
    title: str
    text: str


def load_chunks(path):
    """One chunk per '## ' heading, so each chunk covers one idea."""
    parts = re.split(r"^## ", Path(path).read_text(encoding="utf-8"), flags=re.M)
    chunks = []
    for part in parts[1:]:  # parts[0] is the document title
        title, body = part.split("\n", 1)
        chunks.append(Chunk(title.strip(), body.strip()))
    return chunks


def tokenize(text):
    """'Nested Loops!' -> ['nested', 'loop']"""
    words = re.findall(r"[a-z]+|\d+", text.lower())
    words = [w for w in words if w not in STOPWORDS]
    return [stem(w) for w in words]


def stem(word):
    """Very small stemmer: 'loops' and 'looping' should both count as 'loop'."""
    if len(word) > 6 and word.endswith("ing"):  # the length check protects 'string'
        return word[:-3]
    if len(word) > 3 and word.endswith("s"):
        return word[:-1]
    return word


class Retriever:
    def __init__(self, chunks):
        self.chunks = chunks
        # The title is repeated so that its words count extra.
        docs = [tokenize(f"{c.title} {c.title} {c.text}") for c in chunks]

        # IDF: a word found in few chunks is a strong clue, so it weighs more.
        n = len(docs)
        chunks_with_word = Counter(word for doc in docs for word in set(doc))
        self.idf = {w: math.log((n + 1) / (k + 1)) + 1 for w, k in chunks_with_word.items()}
        # Words that are not in the notes at all get the highest weight. They match
        # no chunk, so they pull the score of an off-topic question down.
        self.unknown_idf = math.log(n + 1) + 1

        self.vectors = [self._vector(doc) for doc in docs]

    def _vector(self, words):
        """{word: weight}, scaled to length 1 so long chunks have no advantage."""
        weights = {
            w: (1 + math.log(count)) * self.idf.get(w, self.unknown_idf)
            for w, count in Counter(words).items()
        }
        length = math.sqrt(sum(v * v for v in weights.values())) or 1
        return {w: v / length for w, v in weights.items()}

    def search(self, question, k=2):
        """Return the k best (chunk, score) pairs. Scores run from 0 to 1."""
        q = self._vector(tokenize(question))
        scored = [
            (chunk, sum(weight * vec.get(word, 0) for word, weight in q.items()))
            for chunk, vec in zip(self.chunks, self.vectors)
        ]
        return sorted(scored, key=lambda pair: pair[1], reverse=True)[:k]
