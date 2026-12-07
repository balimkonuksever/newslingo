"""Scores set v2 of the article-level check, as fixed in IMPLEMENTATION_PLAN.md
(C) before its texts were written: the plain rule against an adjusted rule
whose cut points were fit on set v1's labels.

    python -I -m newslingo_ml.article_eval_v2

The plain rule is set v1's: the mean of a text's sentences' expected levels,
rounded half up. The adjusted rule cuts the same mean at cut points fit on
the 20 blind texts of set v1 with newslingo_ml.ordinal.fit_cutpoints. It
replaces the plain rule only if it gives the user's level on more of the 20
texts of set v2; on a tie, the rule with the lower mean absolute error wins,
and if that ties too, the plain rule stays. The plain rule, unchanged since
set v1, is also scored on all 40 blind texts together. Writes
ml/reports/<date>-article-level-v2.md and .json.
"""

import argparse
import datetime
import json

import numpy as np

from newslingo_ml.article_eval import (
    CLASSIFIER,
    LEVEL_OF,
    MAIN,
    RESAMPLES,
    agreement,
    article_level,
    confusion,
    flag_sentence,
    flags,
    interval,
    read_labels,
    score_group,
    self_agreement,
    sentence_expectations,
)
from newslingo_ml.corpus import LEVEL_NAMES, LEVELS, ML_ROOT
from newslingo_ml.ordinal import apply_cutpoints, fit_cutpoints
from newslingo_ml.sentence_eval import percent, provenance

SETS = ML_ROOT / "data" / "article-set"
LABELS = ML_ROOT / "data" / "article-labels"
PLAIN = "Classifier, mean of sentence levels"
ADJUSTED = "Classifier, adjusted level lines"


def fit_cuts(means: np.ndarray, labels: np.ndarray) -> list[float]:
    """Cut points on the mean sentence level that best match one labeller's
    levels, from the rounding cuts (one labeller stands for both annotators)."""
    return [float(cut) for cut in fit_cutpoints(means, labels, labels)]


def choose_rule(plain: dict[str, float], adjusted: dict[str, float]) -> str:
    """The rule fixed before set v2 was labelled: more texts at the user's
    level wins, then the lower mean absolute error; otherwise the plain rule
    stays."""
    if adjusted["exact"] != plain["exact"]:
        return "adjusted" if adjusted["exact"] > plain["exact"] else "plain"
    return "adjusted" if adjusted["mae"] < plain["mae"] else "plain"


def scored(predicted: np.ndarray, gold: np.ndarray) -> dict:
    return {
        "agreement": agreement(predicted, gold),
        "intervals": {m: interval(predicted, gold, m) for m in ("exact", "within_one")},
    }


def median_seconds(entries: list[dict]) -> float:
    return float(np.median([entry["seconds"] for entry in entries]))


def compare(date: str) -> dict:
    import torch

    v1 = json.loads((SETS / "v1.json").read_text(encoding="utf-8"))
    v2 = json.loads((SETS / "v2.json").read_text(encoding="utf-8"))
    v1_texts = [text for text in v1["texts"] if text["source"] == MAIN]
    v2_texts = v2["texts"]
    labels_v2 = LABELS / "v2.jsonl"
    if not labels_v2.exists():
        raise SystemExit("data/article-labels/v2.jsonl does not exist yet: set v2 has not been labelled.")
    v1_first, _, v1_entries = read_labels(LABELS / "v1.jsonl", {t["id"] for t in v1["texts"]}, "article-labels-v1")
    v2_first, v2_second, v2_entries = read_labels(labels_v2, {t["id"] for t in v2_texts}, "article-labels-v2")
    unlabelled = [text["id"] for text in v2_texts if text["id"] not in v2_first]
    if unlabelled:
        raise SystemExit(f"{len(unlabelled)} texts of set v2 have no label yet: {', '.join(unlabelled)}.")

    expected = sentence_expectations(v1_texts + v2_texts)

    def means(texts: list[dict]) -> np.ndarray:
        return np.array([float(np.mean(expected[t["id"]]["classifier"])) for t in texts])

    v1_labels = np.array([v1_first[t["id"]] for t in v1_texts])
    cuts = fit_cuts(means(v1_texts), v1_labels)
    v1_plain = np.array([article_level(expected[t["id"]]["classifier"]) for t in v1_texts])
    v1_adjusted = apply_cutpoints(means(v1_texts), cuts)

    group = score_group(v2_texts, v2_first, expected)
    v2_labels = np.array([v2_first[t["id"]] for t in v2_texts])
    intended = np.array([LEVEL_OF[t["intended_level"]] for t in v2_texts])
    adjusted = apply_cutpoints(means(v2_texts), cuts)
    plain = np.array([LEVEL_OF[row["classifier"]] for row in group["per_text"]])
    adjusted_scores = scored(adjusted, v2_labels)
    decision = choose_rule(group["scores"][PLAIN]["agreement"], adjusted_scores["agreement"])
    for row, level in zip(group["per_text"], adjusted, strict=True):
        row["adjusted"] = LEVEL_NAMES[int(level)]

    both_plain = np.concatenate([v1_plain, plain])
    both_labels = np.concatenate([v1_labels, v2_labels])
    return {
        "date": date,
        "provenance": provenance(),
        "torch": torch.__version__,
        "classifier": CLASSIFIER,
        "cuts": cuts,
        "fit_on_v1": {"plain": agreement(v1_plain, v1_labels), "adjusted": agreement(v1_adjusted, v1_labels)},
        "v2": {
            **group,
            "scores": {PLAIN: group["scores"][PLAIN], ADJUSTED: adjusted_scores}
            | {name: entry for name, entry in group["scores"].items() if name != PLAIN},
            "flags_adjusted": flags(adjusted, intended, v2_labels),
            "confusion_adjusted": confusion(adjusted, v2_labels),
        },
        "decision": decision,
        "plain_on_all_40": scored(both_plain, both_labels),
        "self_agreement": self_agreement(v2_first, v2_second),
        "median_seconds": {"v1": median_seconds(v1_entries), "v2": median_seconds(v2_entries)},
        "labelled_v2": [min(e["labelled_at"] for e in v2_entries), max(e["labelled_at"] for e in v2_entries)],
    }


def row(name: str, entry: dict) -> str:
    values, intervals = entry["agreement"], entry["intervals"]
    exact, within = intervals["exact"], intervals["within_one"]
    return (
        f"| {name} | {percent(values['exact'])} ({percent(exact[0])}–{percent(exact[1])}) "
        f"| {percent(values['within_one'])} ({percent(within[0])}–{percent(within[1])}) | {values['mae']:.2f} |"
    )


def report(result: dict) -> str:
    v2, cuts = result["v2"], result["cuts"]
    plain, adjusted = v2["scores"][PLAIN]["agreement"], v2["scores"][ADJUSTED]["agreement"]
    texts = v2["texts"]
    lines = [
        f"# CEFR classifier on whole articles, set v2, {result['date']}",
        "",
        "Written by `python -I -m newslingo_ml.article_eval_v2`. Do not edit by hand; rerun it.",
        "",
        "## Setup",
        "",
        f"- Texts: set v2 (`ml/data/article-set/v2.json`), {texts} texts written for it, five per level "
        "from A2 to C1, on subjects set v1 does not cover. Labels: the user's, under protocol "
        "`article-labels-v2` (`ml/data/article-labels/v2.jsonl`), blind to the level each text was written "
        f"for, with each text read in full; labelled from {result['labelled_v2'][0]} to "
        f"{result['labelled_v2'][1]}.",
        f"- Classifier: the four-run average of 2026-11-19 (`{result['classifier']}`). The plain rule is set "
        "v1's: the mean of a text's sentences' expected levels, rounded half up.",
        "- Adjusted rule: the same mean, cut at points fit on the 20 blind texts of set v1 with "
        "`newslingo_ml.ordinal.fit_cutpoints`: "
        + ", ".join(f"{LEVEL_NAMES[n + 1]}/{LEVEL_NAMES[n + 2]} at {cut:.2f}" for n, cut in enumerate(cuts))
        + ". On set v1, where they were fit, they give the user's level on "
        f"{percent(result['fit_on_v1']['adjusted']['exact'])} of texts against the plain rule's "
        f"{percent(result['fit_on_v1']['plain']['exact'])}; only set v2 can tell whether that holds.",
        "- Fixed before set v2 was written: the adjusted rule replaces the plain one only if it gives the user's "
        "level on more of set v2's texts; on a tie, the lower mean absolute error wins; if that ties too, the "
        "plain rule stays.",
        f"- Intervals are 95% bootstrap intervals over texts ({RESAMPLES:,} resamples).",
        f"- This report's code is at `{result['provenance']['commit']}`"
        + (" with uncommitted changes in `ml/`" if result["provenance"]["uncommitted_changes_in_ml"] else "")
        + ".",
        "",
        "## Set v2",
        "",
        "| Model | Same level as the user | Within one level | MAE |",
        "|---|---|---|---|",
        *(row(name, entry) for name, entry in v2["scores"].items()),
        "",
        f"- Second reading, not chosen from (75th percentile of sentence levels): "
        f"{percent(v2['second_reading']['exact'])} the same level as the user.",
        f"- Plain rule: {flag_sentence(v2['flags'], texts)}",
        f"- Adjusted rule: {flag_sentence(v2['flags_adjusted'], texts)}",
        "",
        "## Decision",
        "",
        f"The adjusted rule gives the user's level on {round(adjusted['exact'] * texts)} of {texts} texts, "
        f"the plain rule on {round(plain['exact'] * texts)}; their mean absolute errors are "
        f"{adjusted['mae']:.2f} and {plain['mae']:.2f}. "
        + (
            "By the rule fixed beforehand, the adjusted level lines replace rounding."
            if result["decision"] == "adjusted"
            else "By the rule fixed beforehand, the plain rule stays."
        ),
        "",
        "## The plain rule on all 40 blind texts",
        "",
        "| Model | Same level as the user | Within one level | MAE |",
        "|---|---|---|---|",
        row(PLAIN + ", sets v1 and v2", result["plain_on_all_40"]),
        "",
        "## The user",
        "",
    ]
    retest = result["self_agreement"]
    lines.append(
        f"On the {retest['texts']} texts of set v2 shown twice, the second answer matched the first on "
        f"{percent(retest['exact'])} and was within one level on {percent(retest['within_one'])}. "
        if retest["texts"]
        else "No text of set v2 was answered twice. "
    )
    lines[-1] += (
        f"The median time spent on a text was {result['median_seconds']['v2']:.0f} seconds in set v2, against "
        f"{result['median_seconds']['v1']:.0f} in set v1."
    )
    lines += [
        "",
        "## Each text",
        "",
        "| Text | User | Written for | Plain (mean) | Adjusted | Second reading | Readability |",
        "|---|---|---|---|---|---|---|",
        *(
            f"| {r['id']} | {r['label']} | {r['intended']} | {r['classifier']} ({r['classifier_mean']:.2f}) "
            f"| {r['adjusted']} | {r['second_reading']} | {r['readability']} |"
            for r in v2["per_text"]
        ),
        "",
        "## Confusion matrices on set v2",
        "",
        "Rows are the user's levels, columns the rule's.",
        "",
    ]
    for name, matrix in ((PLAIN, v2["confusion_classifier"]), (ADJUSTED, v2["confusion_adjusted"])):
        lines += [
            f"{name}:",
            "",
            "| User | " + " | ".join(LEVEL_NAMES[level] for level in LEVELS) + " |",
            "|---|" + "---|" * len(LEVELS),
            *(
                f"| {LEVEL_NAMES[level]} | " + " | ".join(str(n) for n in matrix_row) + " |"
                for level, matrix_row in zip(LEVELS, matrix, strict=True)
            ),
            "",
        ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    result = compare(args.date)
    reports = ML_ROOT / "reports"
    (reports / f"{args.date}-article-level-v2.json").write_text(json.dumps(result, indent=2) + "\n")
    (reports / f"{args.date}-article-level-v2.md").write_text(report(result))
    print(report(result))


if __name__ == "__main__":
    main()
