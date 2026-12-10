import numpy as np
import pytest

from newslingo_ml import article_eval_outside
from newslingo_ml.outside_texts import (
    base_level,
    deduplicated,
    is_heading,
    paragraphs,
    runs,
    shares_most_runs,
)


def test_the_title_and_headings_are_left_out_and_each_other_line_is_a_paragraph():
    text = (
        "Memo\n\nTo: All staff\nSubject: Holidays\nPlease book your holidays early.\n"
        "The office closes on 24 December!\nA\n"
    )
    title, kept, headings = paragraphs(text)
    assert title == "Memo"
    assert kept == ["Please book your holidays early.", "The office closes on 24 December!"]
    assert headings == 3


def test_a_first_line_without_a_blank_line_after_it_is_not_a_title():
    title, kept, headings = paragraphs("It rained all day.\nWe stayed inside.")
    assert title is None
    assert kept == ["It rained all day.", "We stayed inside."]
    assert headings == 0


def test_a_short_line_is_prose_when_it_ends_like_a_sentence():
    assert not is_heading("'We're going to win!' says Amundsen.")
    assert not is_heading("He said, 'Go away.'")
    assert not is_heading("Why?")
    assert is_heading("Plot Summary")
    assert is_heading("'We're going to win!' says Amundsen")
    assert not is_heading("This line has more than eight words and no full stop at all")


def test_a_plus_level_counts_as_its_base_level():
    assert base_level("B1+") == 3
    assert base_level("C2") == 6
    with pytest.raises(ValueError):
        base_level("B3")


def test_a_repeated_text_is_kept_once_unless_its_copies_disagree():
    records = [
        {"text": "One  text.", "cefr_level": "A2"},
        {"text": "one text.", "cefr_level": "A2"},
        {"text": "Another text.", "cefr_level": "B1"},
        {"text": "another TEXT.", "cefr_level": "B2"},
        {"text": "A third text.", "cefr_level": "C1"},
    ]
    kept, copies, conflicts = deduplicated(records)
    assert [record["text"] for record in kept] == ["One  text.", "A third text."]
    assert (copies, conflicts) == (1, 1)


def test_a_text_is_the_same_passage_when_half_the_shorter_ones_runs_appear_in_the_other():
    passage = "the quick brown fox jumps over the lazy dog while the farmer watches from the gate"
    excerpt = "the quick brown fox jumps over the lazy dog while the farmer"
    assert shares_most_runs(runs(excerpt), runs(passage))
    assert not shares_most_runs(runs("a completely different text about the weather in spring"), runs(passage))
    assert not shares_most_runs(set(), runs(passage))


def test_halves_take_half_of_each_level_and_follow_the_seed():
    levels = np.array([2] * 5 + [3] * 4 + [6] * 3)
    fit = article_eval_outside.halves(levels)
    assert [int(fit[levels == level].sum()) for level in (2, 3, 6)] == [2, 2, 1]
    assert fit.tolist() == article_eval_outside.halves(levels).tolist()
    assert fit.tolist() != article_eval_outside.halves(levels, seed=1).tolist()


def test_the_most_common_level_takes_the_lower_level_on_a_tie():
    assert article_eval_outside.most_common(np.array([2, 3, 3, 2, 5])) == 2


def synthetic(count: int, rng: np.random.Generator) -> tuple[list[dict], dict]:
    texts, expected = [], {}
    for n in range(count):
        level = 2 + n % 5
        name = "cambridge" if n % 2 else "elg"
        texts.append({"id": f"{name}-{n}", "set": name, "level": level})
        expected[f"{name}-{n}"] = {
            "classifier": rng.normal(1.5 + level * 0.4, 0.3, 12),
            "readability": rng.normal(2 + level * 0.3, 0.5, 12),
        }
    return texts, expected


def test_the_report_renders_from_scores(monkeypatch):
    rng = np.random.default_rng(0)
    texts, expected = synthetic(60, rng)
    cuts = [2.46, 2.67, 3.5, 4.5, 5.5]
    by_set = {name: [t for t in texts if t["set"] == name] for name in ("cambridge", "elg")}
    v2 = {"ids": ["a", "b", "c"], "labels": np.array([2, 3, 5]), "means": np.array([2.3, 3.0, 3.8])}
    stats = {
        "cambridge": {"copies": 6, "titles": 279, "heading_lines": 496, "plus_levels": 0},
        "elg": {"copies": 6, "titles": 11, "heading_lines": 34, "plus_levels": 114, "cambridge_passages": 325},
    }
    data = {name: {"repository": f"UniversalCEFR/{name}", "revision": "abc", "sha256": "0", "licence": "x"}
            for name in ("cambridge", "elg")}
    result = {
        "date": "2026-12-10",
        "provenance": {"commit": "deadbeef", "uncommitted_changes_in_ml": False},
        "app_cuts": cuts,
        "data": data,
        "preparation": stats,
        "sets": {name: article_eval_outside.score_set(group, expected, cuts) for name, group in by_set.items()},
        "fitted_lines": article_eval_outside.fitted_lines(by_set["cambridge"], expected, cuts, v2),
    }
    text = article_eval_outside.report(result)
    assert "## Cambridge exam passages, the main set" in text
    assert "Classifier, lines fit on the other half" in text
    assert "| a | A2 | 2.30 |" in text
    assert result["sets"]["cambridge"]["rank_correlation"]["classifier"]["rho"] > 0.5
