import numpy as np
import pytest

from newslingo_ml.level_signals import anchor_share, sentence_coverage, sentences_level
from newslingo_ml.vocabulary import Lexicon, crossing_level, profile, running_words

ENTRIES = [
    {"headword": "go", "pos": "verb", "level": "A1"},
    {"headword": "child", "pos": "noun", "level": "A1"},
    {"headword": "stop", "pos": "verb", "level": "A1"},
    {"headword": "city", "pos": "noun", "level": "A1"},
    {"headword": "make", "pos": "verb", "level": "A1"},
    {"headword": "do", "pos": "verb", "level": "A1"},
    {"headword": "can", "pos": "modal", "level": "A1"},
    {"headword": "the", "pos": "article", "level": "A1"},
    {"headword": "company", "pos": "noun", "level": "A2"},
    {"headword": "carry", "pos": "verb", "level": "A2"},
    {"headword": "big", "pos": "adjective", "level": "A1"},
    {"headword": "domain", "pos": "noun", "level": "B2"},
    {"headword": "domain", "pos": "noun", "level": "B1"},
    {"headword": "according to", "pos": "preposition", "level": "A2"},
    {"headword": "e-mail", "pos": "noun", "level": "A1"},
]


@pytest.fixture(scope="module")
def lexicon() -> Lexicon:
    return Lexicon.from_entries(ENTRIES)


def test_single_word_headwords_keep_their_lowest_level(lexicon: Lexicon) -> None:
    assert lexicon.levels["domain"] == 3
    assert "according to" not in lexicon.levels
    assert "e-mail" not in lexicon.levels


@pytest.mark.parametrize(
    ("word", "level"),
    [
        ("went", 1),  # irregular
        ("children", 1),  # irregular plural
        ("stopped", 1),  # doubled consonant
        ("cities", 1),
        ("making", 1),  # -ing with the final e restored
        ("carried", 2),
        ("biggest", 1),
        ("company's", 2),
        ("can't", 1),
        ("doesn't", 1),
        ("domains", 3),
        ("zeitgeist", None),
    ],
)
def test_words_find_their_headword(lexicon: Lexicon, word: str, level: int | None) -> None:
    assert lexicon.level(word) == level


def test_running_words_leave_out_numbers_and_split_hyphens() -> None:
    assert running_words("In the 1990s, ICANN’s e-mail said “Don’t go!” to 3D fans.") == [
        "In",
        "the",
        "ICANN's",
        "e",
        "mail",
        "said",
        "Don't",
        "go",
        "to",
        "fans",
    ]


def test_profile_leaves_out_names_but_not_unknown_lower_case_words(lexicon: Lexicon) -> None:
    text_profile = profile(["Brazil and Zeitgeist go.", "The zeitgeist of the city."], lexicon)
    # "Brazil" matches no headword and is capitalised: a name. "Zeitgeist"
    # also appears in lower case, so it is a word above the list, as are
    # "and" and "of", which this small list lacks.
    assert text_profile.names == 1
    assert text_profile.counts == (4, 0, 0, 0, 4)


def test_crossing_level_rounds_to_the_level_that_reaches_the_share() -> None:
    coverage = np.array([0.5, 0.8, 0.9, 0.95, 1.0])
    assert crossing_level(coverage, 0.88) == pytest.approx(2 + 0.8 + 0.5)
    assert round(crossing_level(coverage, 0.88) - 0.5 + 1e-9) == 3  # B1 reaches the share
    assert crossing_level(np.array([0.95, 1.0]), 0.88) == pytest.approx(0.88 / 0.95 + 0.5)
    assert crossing_level(np.array([0.5, 0.7, 0.8, 0.85, 1.0]), 0.88) == pytest.approx(4 + 0.2 + 0.5)


def test_sentences_level_pools_the_sentence_probabilities() -> None:
    probabilities = np.array([[0, 1, 0, 0, 0, 0], [0, 0, 0, 1, 0, 0]], dtype=float)
    assert sentence_coverage(probabilities).tolist() == [0, 0.5, 0.5, 1, 1, 1]
    assert round(sentences_level(probabilities, 0.88) - 0.5 + 1e-9) == 4


def test_anchor_share_prefers_the_closest_and_then_the_lower_share() -> None:
    table = {share: {2: 2.0, 3: 3.0, 4: 4.0, 5: 5.0} for share in (0.8, 0.9)}
    table[0.8] = {2: 2.5, 3: 3.0, 4: 4.0, 5: 5.0}
    assert anchor_share({**{s: table[0.8] for s in _shares()}, 0.9: table[0.9]}) == 0.9


def _shares() -> tuple[float, ...]:
    from newslingo_ml.level_signals import SHARES

    return tuple(share for share in SHARES if share != 0.9)
