import json

import numpy as np
import pytest

from newslingo_ml import article_eval


def test_an_article_level_is_the_mean_of_its_sentences_rounded_half_up():
    assert article_eval.article_level([3.0, 4.0]) == 4
    assert article_eval.article_level([3.0, 3.9, 4.0]) == 4
    assert article_eval.article_level([3.0, 3.2, 3.9]) == 3
    assert article_eval.article_level([0.2, 0.4]) == 1
    assert article_eval.article_level([6.4, 6.6]) == 6


def test_the_second_reading_is_the_upper_quartile():
    assert article_eval.upper_quartile_level([2.0, 2.0, 2.0, 5.0]) == 3
    assert article_eval.upper_quartile_level([2.0, 2.0, 2.0, 2.0]) == 2


def entry(position: int, text_id: str, level: str, protocol: str = article_eval.PROTOCOL) -> str:
    return json.dumps(
        {
            "position": position,
            "text_id": text_id,
            "level": level,
            "protocol": protocol,
            "labeller": "owner",
            "labelled_at": f"2026-11-29T12:{position:02d}:00Z",
            "seconds": 60,
        }
    )


def test_a_label_is_the_first_answer_and_a_repeat_is_the_second(tmp_path):
    path = tmp_path / "labels.jsonl"
    lines = [entry(3, "b", "B1"), entry(1, "a", "A2"), entry(2, "c", "C1"), entry(4, "a", "B1")]
    path.write_text("\n".join(lines))
    first, second, entries = article_eval.read_labels(path, {"a", "b", "c"})
    assert first == {"a": 2, "b": 3, "c": 5}
    assert second == {"a": 3}
    assert [e["position"] for e in entries] == [1, 2, 3, 4]


@pytest.mark.parametrize(
    "lines",
    [
        [entry(1, "a", "A2", protocol="another-protocol")],
        [entry(1, "z", "A2")],
        [entry(1, "a", "A2"), entry(2, "a", "A2"), entry(3, "a", "B1")],
    ],
)
def test_labels_from_another_protocol_another_set_or_a_third_answer_are_refused(tmp_path, lines):
    path = tmp_path / "labels.jsonl"
    path.write_text("\n".join(lines))
    with pytest.raises(SystemExit):
        article_eval.read_labels(path, {"a", "b"})


def test_agreement_counts_exact_within_one_and_the_mean_error():
    scores = article_eval.agreement(np.array([2, 3, 5, 6]), np.array([2, 4, 3, 6]))
    assert scores == {"exact": 0.5, "within_one": 0.75, "mae": 0.75}


def test_flags_compare_the_classifier_with_the_level_written_for():
    intended = np.array([2, 3, 4, 5])
    gold = np.array([3, 3, 4, 4])  # the first and last texts missed their level
    classified = np.array([3, 3, 5, 4])  # flags both misses and one hit
    assert article_eval.flags(classified, intended, gold) == {
        "missed": 2,
        "hit": 2,
        "flagged_when_missed": 1.0,
        "flagged_when_hit": 0.5,
    }


def test_confusion_rows_are_the_users_levels():
    matrix = article_eval.confusion(np.array([2, 3, 3]), np.array([2, 2, 3]))
    assert matrix[1][1:3] == [1, 1]
    assert matrix[2][2] == 1
    assert sum(map(sum, matrix)) == 3


def test_self_agreement_compares_the_two_answers_for_each_repeated_text():
    assert article_eval.self_agreement({"a": 2, "b": 4, "c": 5}, {"a": 2, "b": 5}) == {
        "texts": 2,
        "exact": 0.5,
        "within_one": 1.0,
        "mae": 0.5,
    }
    assert article_eval.self_agreement({"a": 2}, {}) == {"texts": 0}


def test_the_flag_sentence_reads_right_when_nothing_or_everything_missed():
    assert "matches the level written for on all 4 texts" in article_eval.flag_sentence(
        {"missed": 0, "hit": 4, "flagged_when_missed": None, "flagged_when_hit": 0.25}, 4
    )
    assert article_eval.flag_sentence(
        {"missed": 2, "hit": 0, "flagged_when_missed": 0.5, "flagged_when_hit": None}, 2
    ).endswith("50.0% of those.")
