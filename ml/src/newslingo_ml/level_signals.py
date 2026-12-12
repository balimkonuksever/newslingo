"""Text-level readings for separating the article levels, on the CEFR scale
1 (A1) … 6 (C2), so that rounding half up gives a level with no fitted line
(IMPLEMENTATION_PLAN.md, C, fixed on 2026-12-12).

- Mean: the mean of the sentences' expected levels under the classifier,
  the app's reading since 2026-11-29.
- Words: the level at which the text's running words, by the CEFR-J
  Wordlist, first reach a share of the text (newslingo_ml.vocabulary).
- Sentences: the level at which the classifier's sentence probabilities,
  pooled over the text, first reach the same share: the level a reader needs
  to manage that share of the text's sentences.

The share is set on CEFR-SP's training split, where the sentences the
annotators put at each level should reach it at their own level by the word
list. Nothing licence-clean sets a share for the sentences reading, which
borrows the words' share and is evidence only. RULE and SHARE are the rule
fixed in the plan on 2026-12-12 from the development report, before the test.
"""

from collections.abc import Callable, Sequence

import numpy as np

from newslingo_ml.corpus import LEVELS, Sentence
from newslingo_ml.text import detokenize
from newslingo_ml.vocabulary import Lexicon, Profile, crossing_level, profile

SHARES = tuple(round(0.80 + 0.01 * step, 2) for step in range(20))
# Fixed on 2026-12-12 by ml/reports/2026-12-12-article-level-separation-dev.md.
SHARE = 0.88
RULE = "words"
# Readings whose share the training split sets; the others borrow it.
ANCHORED = ("words", "mean and words, averaged")
# The levels the word list can place a body of sentences at: A1 and C2 are
# left out, A1 for its 41 training sentences and C2 because the list ends at B2.
ANCHOR_LEVELS = (2, 3, 4, 5)


def mean_level(probabilities: np.ndarray) -> float:
    return float(np.mean(probabilities @ np.arange(1, len(LEVELS) + 1)))


def sentence_coverage(probabilities: np.ndarray) -> np.ndarray:
    """The share of a text's sentence probability mass at or below each level."""
    return np.cumsum(probabilities.mean(axis=0))


def sentences_level(probabilities: np.ndarray, share: float) -> float:
    return crossing_level(sentence_coverage(probabilities), share)


def words_level(text_profile: Profile, share: float) -> float:
    return crossing_level(text_profile.coverage(), share)


def anchor_table(sentences: Sequence[Sentence], lexicon: Lexicon) -> dict[float, dict[int, float]]:
    """For each share, the words level of all the training sentences an
    annotator put at each level, pooled: each sentence counts once under each
    annotator's level."""
    pooled = {level: np.zeros(5) for level in LEVELS}
    for sentence in sentences:
        counts = np.array(profile([detokenize(sentence.text)], lexicon).counts)
        for level in (sentence.level_a, sentence.level_b):
            pooled[level] += counts
    return {
        share: {
            level: crossing_level(np.cumsum(counts) / counts.sum(), share)
            for level, counts in pooled.items()
            if counts.sum()
        }
        for share in SHARES
    }


def anchor_share(table: dict[float, dict[int, float]]) -> float:
    """The share at which the pooled sentences of A2 to C1 land closest to
    their own level, by mean absolute difference; the lower share on a tie."""
    return min(SHARES, key=lambda share: (anchor_error(table[share]), share))


def anchor_error(levels: dict[int, float]) -> float:
    return float(np.mean([abs(levels[level] - level) for level in ANCHOR_LEVELS]))


Reading = Callable[[np.ndarray, Profile], float]


def readings(share: float) -> dict[str, Reading]:
    """The candidate readings at a share, each a value on the CEFR scale."""

    def words(_: np.ndarray, p: Profile) -> float:
        return words_level(p, share)

    def sentences(probabilities: np.ndarray, _: Profile) -> float:
        return sentences_level(probabilities, share)

    return {
        "mean": lambda probabilities, _: mean_level(probabilities),
        "words": words,
        "sentences": sentences,
        "mean and words, averaged": lambda pr, p: (mean_level(pr) + words(pr, p)) / 2,
        "sentences and words, averaged": lambda pr, p: (sentences(pr, p) + words(pr, p)) / 2,
    }
