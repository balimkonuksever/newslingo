"""A text's vocabulary profile by the CEFR-J Wordlist: the share of its running
words at or below each level from A1 to B2 (IMPLEMENTATION_PLAN.md, C,
fixed on 2026-12-12).

Kept deliberately simple, because the app would compute the same profile in
Node: words are looked up with their regular endings undone by rule and
irregular forms from ml/data/irregular-forms.json, and a word's level is the
lowest level of any headword it could belong to, whatever its part of
speech. Numbers are left out, and so are names: a capitalised word that
matches no headword and never appears in lower case in the same text.
A word that matches no headword is above B2.
"""

import json
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from newslingo_ml.corpus import ML_ROOT

IRREGULAR_PATH = ML_ROOT / "data" / "irregular-forms.json"
LIST_LEVELS = {"A1": 1, "A2": 2, "B1": 3, "B2": 4}
ABOVE_LIST = 5
# Runs of letters, digits and apostrophes; hyphens and other marks split words.
RUN = re.compile(r"[\w'’]+")
HEADWORD = re.compile(r"[a-z]+(?:'[a-z]+)*")
SHORTENED = {"ca": "can", "wo": "will", "sha": "shall"}
SHORTEST_STEM = 3


def _undoubled(stem: str) -> list[str]:
    """A stem, and the stem without a doubled final letter ("stopp", "stop")."""
    if len(stem) >= 2 and stem[-1] == stem[-2]:
        return [stem, stem[:-1]]
    return [stem]


def regular_stems(word: str) -> list[str]:
    """Headwords a word could be with a regular ending undone: plurals and
    third persons, past forms, -ing forms, comparatives and superlatives."""
    stems: list[str] = []
    if word.endswith("ies"):
        stems.append(word[:-3] + "y")
    if word.endswith("ves"):
        stems += [word[:-3] + "f", word[:-3] + "fe"]
    if word.endswith("es"):
        stems.append(word[:-2])
    if word.endswith("s") and not word.endswith("ss"):
        stems.append(word[:-1])
    if word.endswith("ied"):
        stems.append(word[:-3] + "y")
    if word.endswith("ed"):
        stems += _undoubled(word[:-2]) + [word[:-1]]
    if word.endswith("ing"):
        stems += _undoubled(word[:-3]) + [word[:-3] + "e"]
    if word.endswith("ier"):
        stems.append(word[:-3] + "y")
    if word.endswith("iest"):
        stems.append(word[:-4] + "y")
    if word.endswith("er"):
        stems += _undoubled(word[:-2]) + [word[:-1]]
    if word.endswith("est"):
        stems += _undoubled(word[:-3]) + [word[:-2]]
    return [stem for stem in stems if len(stem) >= SHORTEST_STEM]


@dataclass(frozen=True)
class Lexicon:
    """Headword levels (1 = A1 … 4 = B2) and irregular forms' headwords."""

    levels: dict[str, int]
    irregular: dict[str, tuple[str, ...]]

    @classmethod
    def from_entries(cls, entries: Iterable[dict[str, str]]) -> "Lexicon":
        """One level per single-word headword: the lowest of its entries.
        Phrases and hyphenated headwords cannot match a single running word
        and are left out."""
        levels: dict[str, int] = {}
        for entry in entries:
            headword = entry["headword"].lower().replace("’", "'")
            if HEADWORD.fullmatch(headword):
                level = LIST_LEVELS[entry["level"]]
                levels[headword] = min(level, levels.get(headword, level))
        forms: dict[str, list[str]] = {}
        for base, inflected in json.loads(IRREGULAR_PATH.read_text())["forms"].items():
            for form in inflected:
                forms.setdefault(form, []).append(base)
        return cls(levels, {form: tuple(bases) for form, bases in forms.items()})

    @classmethod
    def load(cls) -> "Lexicon":
        from newslingo_ml.level_sources import load_wordlist

        return cls.from_entries(load_wordlist())

    def candidates(self, word: str) -> list[str]:
        """Every headword a lower-case running word could belong to."""
        found = [word]
        if word.endswith("n't"):
            base = word[:-3]
            return found + self.candidates(SHORTENED.get(base, base))
        if "'" in word:
            return found + self.candidates(word.split("'")[0])
        found += self.irregular.get(word, ())
        for stem in regular_stems(word):
            found += [stem, *self.irregular.get(stem, ())]
        return found

    def level(self, word: str) -> int | None:
        """The lowest level of any headword the word could be, or None."""
        levels = [self.levels[c] for c in self.candidates(word) if c in self.levels]
        return min(levels) if levels else None


def running_words(text: str) -> list[str]:
    """A text's words as written, apostrophes straightened; a run holding a
    digit is a number and is left out."""
    words = []
    for run in RUN.findall(text):
        word = run.replace("’", "'").strip("'")
        if word and not any(ch.isdigit() or ch == "_" for ch in word):
            words.append(word)
    return words


@dataclass(frozen=True)
class Profile:
    """How many running words sit at each level, 1 = A1 … 4 = B2 and 5 for
    words above the list, with names and numbers left out."""

    counts: tuple[int, int, int, int, int]
    names: int

    @property
    def words(self) -> int:
        return sum(self.counts)

    def coverage(self) -> np.ndarray:
        """The share of running words at or below A1, A2, B1, B2 and C1;
        the last is 1, since words above the list count as C1."""
        total = max(self.words, 1)
        return np.cumsum(self.counts) / total


def profile(paragraphs: Iterable[str], lexicon: Lexicon) -> Profile:
    words = [word for paragraph in paragraphs for word in running_words(paragraph)]
    lower_seen = {word for word in words if not word[0].isupper()}
    counts: Counter[int] = Counter()
    names = 0
    for word in words:
        lower = word.lower()
        level = lexicon.level(lower)
        if level is None:
            if word[0].isupper() and lower not in lower_seen:
                names += 1
                continue
            if len(lower) == 1:
                continue  # a lone letter, as in "e-mail" or "U.S."
            level = ABOVE_LIST
        counts[level] += 1
    return Profile(tuple(counts[level] for level in range(1, ABOVE_LIST + 1)), names)


def crossing_level(coverage: np.ndarray, share: float) -> float:
    """The level, on the CEFR scale 1 (A1) … 6 (C2), at which a cumulative
    coverage first reaches `share`, interpolated within the level and placed
    so that rounding half up gives that level: a coverage that reaches the
    share at level L gives a value in (L - 0.5, L + 0.5].

    Used for both signals: a reader at a level knows the words at or below
    it, and manages the sentences the classifier puts at or below it."""
    previous = 0.0
    for index, reached in enumerate(coverage):
        if reached >= share:
            fraction = (share - previous) / (reached - previous) if reached > previous else 1.0
            return index + fraction + 0.5
        previous = float(reached)
    return float(len(coverage)) + 0.5
