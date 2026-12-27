"""Scores the classifier's article levels against the levels the user gave
the texts of the article set, as fixed in IMPLEMENTATION_PLAN.md (C) before
any text was written or labelled.

    python -I -m newslingo_ml.article_eval [--labels data/article-labels/v1.jsonl]

The set is ml/data/article-set/v1.json, written by scripts/article-set.ts with
each paragraph split into sentences as the app splits them. A text's level
under a model is the mean of its sentences' expected levels, rounded half up:
the one rule scored. The 75th percentile of the same expected levels is shown
beside it as a second reading, never chosen from. The readability formula's
sentence levels are combined by the same rule, and the level each text was
written for is scored too, which also measures how often written articles
hit their target.

Each text's label is the user's first answer for it; the six texts shown
again at the end measure the user's agreement with themself. The 20 texts
written for the set are the main result. The published articles are scored
apart, because the user reviewed them with their levels showing. Writes
ml/reports/<date>-article-level.md and .json.
"""

import argparse
import datetime
import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from newslingo_ml.corpus import LEVEL_NAMES, LEVELS, ML_ROOT
from newslingo_ml.sentence_eval import SEED, percent, provenance

SET_PATH = ML_ROOT / "data" / "article-set" / "v1.json"
LABELS_PATH = ML_ROOT / "data" / "article-labels" / "v1.jsonl"
PROTOCOL = "article-labels-v1"
# The classifier chosen on 2026-11-19 and kept on 2026-11-25.
CLASSIFIER = "reports/2026-11-19-ensemble-dev-all-four.json"
LEVEL_OF = {name: level for level, name in LEVEL_NAMES.items()}
MAIN = "written for the set"
PUBLISHED = "published article"
RESAMPLES = 1000


def round_half_up(value: float) -> int:
    """As JavaScript's Math.round, so the app can give the same level."""
    return int(np.clip(np.floor(value + 0.5), 1, 6))


def article_level(expected: Sequence[float]) -> int:
    """The rule fixed before labelling: the mean of the sentences' expected
    levels, rounded half up."""
    return round_half_up(float(np.mean(expected)))


def upper_quartile_level(expected: Sequence[float]) -> int:
    """The second reading, never chosen from: the 75th percentile of the
    sentences' expected levels, rounded half up."""
    return round_half_up(float(np.percentile(expected, 75)))


def read_labels(
    path: Path, text_ids: set[str], protocol: str = PROTOCOL
) -> tuple[dict[str, int], dict[str, int], list[dict]]:
    """Each text's label (the user's first answer for it), each repeated
    text's second answer, and every entry as it was read."""
    entries = sorted(
        (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()),
        key=lambda entry: entry["position"],
    )
    first: dict[str, int] = {}
    second: dict[str, int] = {}
    for entry in entries:
        if entry["protocol"] != protocol:
            raise SystemExit(
                f"Position {entry['position']} was labelled under {entry['protocol']}, not {protocol}."
            )
        if entry["text_id"] not in text_ids:
            raise SystemExit(f"Position {entry['position']} names {entry['text_id']}, which is not in the set.")
        level = LEVEL_OF[entry["level"]]
        if entry["text_id"] not in first:
            first[entry["text_id"]] = level
        elif entry["text_id"] not in second:
            second[entry["text_id"]] = level
        else:
            raise SystemExit(f"{entry['text_id']} has more than two answers.")
    return first, second, entries


def agreement(predicted: np.ndarray, gold: np.ndarray) -> dict[str, float]:
    return {
        "exact": float(np.mean(predicted == gold)),
        "within_one": float(np.mean(np.abs(predicted - gold) <= 1)),
        "mae": float(np.mean(np.abs(predicted - gold))),
    }


def interval(predicted: np.ndarray, gold: np.ndarray, metric: str, seed: int = SEED) -> tuple[float, float]:
    """A 95% percentile bootstrap interval over texts."""
    rng = np.random.default_rng(seed)
    count = len(gold)
    values = []
    for _ in range(RESAMPLES):
        index = rng.integers(0, count, count)
        values.append(agreement(predicted[index], gold[index])[metric])
    low, high = np.percentile(values, [2.5, 97.5])
    return float(low), float(high)


def flags(classified: np.ndarray, intended: np.ndarray, gold: np.ndarray) -> dict[str, float | int | None]:
    """How often the classifier flags a text, by disagreeing with the level
    it was written for, among the texts the user says missed that level and
    among those the user says hit it."""
    missed = gold != intended
    flagged = classified != intended
    return {
        "missed": int(np.sum(missed)),
        "hit": int(np.sum(~missed)),
        "flagged_when_missed": float(np.mean(flagged[missed])) if missed.any() else None,
        "flagged_when_hit": float(np.mean(flagged[~missed])) if (~missed).any() else None,
    }


def confusion(predicted: np.ndarray, gold: np.ndarray) -> list[list[int]]:
    """Rows are the user's levels, columns predicted levels."""
    return [[int(np.sum((gold == row) & (predicted == column))) for column in LEVELS] for row in LEVELS]


def sentence_expectations(texts: list[dict]) -> dict[str, dict[str, np.ndarray]]:
    """Each text's sentences' expected levels under the classifier and the
    readability formula."""
    from newslingo_ml.ensemble import average_probabilities
    from newslingo_ml.features import fk_grade, sentence_words
    from newslingo_ml.transformer_eval import References, load_model

    classifier = load_model(CLASSIFIER)
    references = References.fit()
    sentences = [s for text in texts for paragraph in text["paragraphs"] for s in paragraph["sentences"]]
    classifier_probabilities = average_probabilities(classifier["members"], sentences)
    readability_probabilities = references.readability.predict_proba(
        np.array([[fk_grade(sentence_words(s))] for s in sentences])
    )
    readability_levels = np.asarray(references.readability.classes_, dtype=float)
    expected = {
        "classifier": classifier_probabilities @ np.arange(1, len(LEVELS) + 1),
        "readability": readability_probabilities @ readability_levels,
    }
    result: dict[str, dict[str, np.ndarray]] = {}
    start = 0
    for text in texts:
        count = sum(len(paragraph["sentences"]) for paragraph in text["paragraphs"])
        result[text["id"]] = {name: values[start : start + count] for name, values in expected.items()}
        start += count
    return result


def score_group(texts: list[dict], gold: dict[str, int], expected: dict[str, dict[str, np.ndarray]]) -> dict:
    ids = [text["id"] for text in texts]
    labels = np.array([gold[text_id] for text_id in ids])
    intended = np.array([LEVEL_OF[text["intended_level"]] for text in texts])
    predictions = {
        "Classifier, mean of sentence levels": np.array([article_level(expected[i]["classifier"]) for i in ids]),
        "Readability formula, mean of sentence levels": np.array(
            [article_level(expected[i]["readability"]) for i in ids]
        ),
        "Level the text was written for": intended,
    }
    second_reading = np.array([upper_quartile_level(expected[i]["classifier"]) for i in ids])
    classified = predictions["Classifier, mean of sentence levels"]
    return {
        "texts": len(ids),
        "scores": {
            name: {
                "agreement": agreement(predicted, labels),
                "intervals": {m: interval(predicted, labels, m) for m in ("exact", "within_one")},
            }
            for name, predicted in predictions.items()
        },
        "second_reading": agreement(second_reading, labels),
        "flags": flags(classified, intended, labels),
        "confusion_classifier": confusion(classified, labels),
        "per_text": [
            {
                "id": text_id,
                "label": LEVEL_NAMES[int(labels[n])],
                "intended": LEVEL_NAMES[int(intended[n])],
                "classifier": LEVEL_NAMES[int(classified[n])],
                "classifier_mean": round(float(np.mean(expected[text_id]["classifier"])), 3),
                "second_reading": LEVEL_NAMES[int(second_reading[n])],
                "readability": LEVEL_NAMES[int(predictions["Readability formula, mean of sentence levels"][n])],
            }
            for n, text_id in enumerate(ids)
        ],
    }


def self_agreement(first: dict[str, int], second: dict[str, int]) -> dict:
    ids = sorted(second)
    one = np.array([first[i] for i in ids])
    two = np.array([second[i] for i in ids])
    return {"texts": len(ids), **agreement(two, one)} if ids else {"texts": 0}


def flag_sentence(flags_: dict, texts: int) -> str:
    """How the classifier's disagreements with the level written for line up
    with the user's, in words."""
    missed, hit = flags_["missed"], flags_["hit"]
    when_missed, when_hit = flags_["flagged_when_missed"], flags_["flagged_when_hit"]
    if missed == 0:
        return (
            f"The user's level matches the level written for on all {texts} texts; the classifier disagrees "
            f"with it on {percent(when_hit)} of them."
        )
    sentence = (
        f"The user's level differs from the level written for on {missed} of {texts} texts, and the classifier "
        f"disagrees with the level written for on {percent(when_missed)} of those"
    )
    if hit == 0:
        return sentence + "."
    return sentence + f", and on {percent(when_hit)} of the {hit} the user says hit it."


def report(result: dict) -> str:
    main, published = result["main"], result["published"]
    lines = [
        f"# CEFR classifier on whole articles, {result['date']}",
        "",
        "Written by `python -I -m newslingo_ml.article_eval`. Do not edit by hand; rerun it.",
        "",
        "## Setup",
        "",
        f"- Texts: set {result['set_version']} (`ml/data/article-set/v1.json`): {main['texts']} texts written for "
        f"the set in a Claude Code session, five per level from A2 to C1, and {published['texts']} published "
        "written articles.",
        f"- Labels: the user's, under protocol `{PROTOCOL}` (`ml/{result['labels']}`), one level per text from A1 "
        "to C2, given blind to the level each text was written for, one text at a time in a seeded order. A text's "
        "label is the first answer; six texts were shown again at the end to measure the user's agreement with "
        f"themself. Labelled from {result['labelled_from']} to {result['labelled_to']}.",
        f"- Classifier: the four-run average of 2026-11-19 (`{CLASSIFIER}`). A text's level is the mean of "
        "its sentences' expected levels, rounded half up: the only rule scored, fixed before any text was "
        "written. Sentences are split as the app splits them.",
        "- Baselines: the readability formula's sentence levels combined by the same rule, and the level each text "
        "was written for.",
        "- The published articles are reported apart: the user reviewed them with their levels showing, so their "
        "labels are not blind.",
        f"- Intervals are 95% bootstrap intervals over texts ({RESAMPLES:,} resamples). With so few texts they "
        "are wide.",
        f"- This report's code is at `{result['provenance']['commit']}`"
        + (" with uncommitted changes in `ml/`" if result["provenance"]["uncommitted_changes_in_ml"] else "")
        + ".",
        "",
    ]
    groups = (("The 20 texts written for the set", main), ("The published articles, not blind", published))
    for title, group in groups:
        lines += [
            f"## {title}",
            "",
            "| Model | Same level as the user | Within one level | MAE |",
            "|---|---|---|---|",
        ]
        for name, entry in group["scores"].items():
            values, intervals = entry["agreement"], entry["intervals"]
            exact, within = intervals["exact"], intervals["within_one"]
            lines.append(
                f"| {name} | {percent(values['exact'])} ({percent(exact[0])}–{percent(exact[1])}) "
                f"| {percent(values['within_one'])} ({percent(within[0])}–{percent(within[1])}) "
                f"| {values['mae']:.2f} |"
            )
        second = group["second_reading"]
        flags_ = group["flags"]
        lines += [
            "",
            f"- Second reading, not chosen from (75th percentile of sentence levels): {percent(second['exact'])} "
            f"the same level as the user, {percent(second['within_one'])} within one.",
            f"- {flag_sentence(flags_, group['texts'])}",
            "",
            "| Text | User | Written for | Classifier (mean) | Second reading | Readability |",
            "|---|---|---|---|---|---|",
        ]
        for row in group["per_text"]:
            lines.append(
                f"| {row['id']} | {row['label']} | {row['intended']} | {row['classifier']} "
                f"({row['classifier_mean']:.2f}) | {row['second_reading']} | {row['readability']} |"
            )
        lines.append("")
    retest = result["self_agreement"]
    lines += ["## The user's agreement with themself", ""]
    if retest["texts"]:
        lines.append(
            f"On the {retest['texts']} texts shown twice, the second answer matched the first on "
            f"{percent(retest['exact'])} and was within one level on {percent(retest['within_one'])}."
        )
    else:
        lines.append("No text was answered twice.")
    lines += [
        "",
        "## Confusion matrix of the classifier on the 20 texts written for the set",
        "",
        "Rows are the user's levels, columns the classifier's.",
        "",
        "| User | " + " | ".join(LEVEL_NAMES[level] for level in LEVELS) + " |",
        "|---|" + "---|" * len(LEVELS),
    ]
    for level, row in zip(LEVELS, main["confusion_classifier"], strict=True):
        lines.append(f"| {LEVEL_NAMES[level]} | " + " | ".join(str(n) for n in row) + " |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--labels", default=str(LABELS_PATH.relative_to(ML_ROOT)))
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args()

    labels_path = ML_ROOT / args.labels
    if not labels_path.exists():
        raise SystemExit(f"{args.labels} does not exist yet: the texts have not been labelled.")
    article_set = json.loads(SET_PATH.read_text(encoding="utf-8"))
    texts = article_set["texts"]
    first, second, entries = read_labels(labels_path, {text["id"] for text in texts})
    unlabelled = [text["id"] for text in texts if text["id"] not in first]
    if unlabelled:
        raise SystemExit(f"{len(unlabelled)} texts have no label yet: {', '.join(unlabelled)}.")

    import torch

    expected = sentence_expectations(texts)
    result = {
        "date": args.date,
        "set_version": article_set["version"],
        "labels": args.labels,
        "labelled_from": min(entry["labelled_at"] for entry in entries),
        "labelled_to": max(entry["labelled_at"] for entry in entries),
        "provenance": provenance(),
        "torch": torch.__version__,
        "classifier": CLASSIFIER,
        "main": score_group([t for t in texts if t["source"] == MAIN], first, expected),
        "published": score_group([t for t in texts if t["source"] == PUBLISHED], first, expected),
        "self_agreement": self_agreement(first, second),
    }
    reports = ML_ROOT / "reports"
    (reports / f"{args.date}-article-level.json").write_text(json.dumps(result, indent=2) + "\n")
    (reports / f"{args.date}-article-level.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
