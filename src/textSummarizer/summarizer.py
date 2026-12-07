"""Rank and select source sentences without a model or external service."""

import re
from collections import defaultdict
from dataclasses import dataclass
from math import ceil, log1p, sqrt

MAX_INPUT_LENGTH = 20_000
LENGTH_RATIOS = {"brief": 0.25, "balanced": 0.40, "detailed": 0.60}
WORD_PATTERN = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
SENTENCE_BREAK = re.compile(r"""([.!?…]+[”’"')\]]*)\s+""")
ABBREVIATION = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|e\.g|i\.e|(?:[A-Z]\.)+[A-Z]|[A-Z])\.$"
)
STOP_WORDS = frozenset(
    """
    a about after all also am an and any are as at be because been before being
    both but by can could did do does doing down during each few for from had
    has have having he her here hers him his how i if in into is it its may me
    more most much my no nor not of on once only or other our ours out over
    same she should so some such than that the their theirs them then there
    these they this those through to too under up us very was we were what
    when where which while who whom why will with would you your yours
    """.split()
)


@dataclass(frozen=True)
class Summary:
    sentences: tuple[str, ...]
    input_words: int
    summary_words: int

    @property
    def text(self) -> str:
        return " ".join(self.sentences)

    @property
    def reduction_percent(self) -> int:
        return round(100 * (self.input_words - self.summary_words) / self.input_words)


def split_sentences(text: str) -> list[str]:
    sentences = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = " ".join(paragraph.split())
        start = 0
        for boundary in SENTENCE_BREAK.finditer(paragraph):
            candidate = paragraph[start:boundary.end(1)]
            if ABBREVIATION.search(candidate):
                continue
            if WORD_PATTERN.search(candidate):
                sentences.append(candidate)
            start = boundary.end()
        remainder = paragraph[start:]
        if WORD_PATTERN.search(remainder):
            sentences.append(remainder)
    return sentences


def summarize(text: str, length: str = "balanced") -> Summary:
    """Return original sentences ranked by term frequency, position, and overlap."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Enter some text to summarize.")
    if len(text) > MAX_INPUT_LENGTH:
        raise ValueError(f"Text must be {MAX_INPUT_LENGTH:,} characters or fewer.")
    if not isinstance(length, str) or length not in LENGTH_RATIOS:
        raise ValueError("Length must be brief, balanced, or detailed.")

    source_sentences = split_sentences(text)
    if not source_sentences:
        raise ValueError("Enter text that contains words or numbers.")
    input_words = len(WORD_PATTERN.findall(text))
    unique_sentences: dict[tuple[str, ...], str] = {}
    for sentence in source_sentences:
        words = tuple(WORD_PATTERN.findall(sentence.casefold()))
        unique_sentences.setdefault(words, sentence)

    sentences = list(unique_sentences.values())
    sentence_terms = [set(words) - STOP_WORDS for words in unique_sentences]
    term_sentences: dict[str, set[int]] = defaultdict(set)
    for index, terms in enumerate(sentence_terms):
        for word in terms:
            term_sentences[word].add(index)
    scores = [
        sum(log1p(len(term_sentences[word])) for word in sorted(terms)) / sqrt(len(words))
        + 0.35 / (index + 1)
        for index, (words, terms) in enumerate(zip(unique_sentences, sentence_terms))
    ]
    max_score = max(scores)
    target = max(1, ceil(len(sentences) * LENGTH_RATIOS[length]))
    remaining = set(range(len(sentences)))
    overlap_penalties = [0.0] * len(sentences)
    selected = []
    for _ in range(target):
        index = max(
            remaining,
            key=lambda i: (scores[i] / max_score - 0.35 * overlap_penalties[i], -i),
        )
        selected.append(index)
        remaining.remove(index)
        if len(selected) == target:
            break
        related = set()
        for word in sentence_terms[index]:
            related.update(term_sentences[word])
        for candidate in remaining & related:
            terms = sentence_terms[candidate]
            union_size = len(terms | sentence_terms[index])
            overlap = len(terms & sentence_terms[index]) / union_size
            overlap_penalties[candidate] = max(overlap, overlap_penalties[candidate])

    result = tuple(sentences[index] for index in sorted(selected))
    return Summary(result, input_words, sum(len(WORD_PATTERN.findall(s)) for s in result))
