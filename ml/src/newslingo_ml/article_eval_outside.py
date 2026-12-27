"""Scores the classifier's article levels on whole texts levelled outside the
project, as fixed in IMPLEMENTATION_PLAN.md (C) on 2026-12-10, before any of
these texts was scored.

    python -I -m newslingo_ml.outside_texts
    pnpm exec tsx scripts/outside-texts.ts
    python -I -m newslingo_ml.article_eval_outside

The main set is the Cambridge English Readability Dataset, each passage at
its exam's level. The second, reported apart, is the rest of EDIA's English
CEFR set for the European Language Grid, whose levels' origin is not stated.
Scored on both: the app's rule since 2026-12-07 (level lines on the mean of
the sentences' expected levels), the plain rule (the same mean rounded half
up), the readability formula by the plain rule, and the most common level.
Then, as evidence only, level lines fit on a seeded half of the Cambridge
passages are scored on the other half and on the user's 20 blind texts of
set v2, beside the app's lines. Writes
ml/reports/<date>-article-level-outside.md and .json.
"""

import argparse
import datetime
import json

import numpy as np
from scipy.stats import spearmanr

from newslingo_ml.article_eval import (
    CLASSIFIER,
    RESAMPLES,
    agreement,
    confusion,
    interval,
    read_labels,
    round_half_up,
    sentence_expectations,
)
from newslingo_ml.corpus import LEVEL_NAMES, LEVELS, ML_ROOT
from newslingo_ml.ordinal import apply_cutpoints, fit_cutpoints
from newslingo_ml.outside_texts import MAIN, PREPARED_PATH, SECOND, SPLIT_PATH, load_manifest, verify
from newslingo_ml.sentence_eval import SEED, percent, provenance

# The app's level lines since 2026-12-07, fit on set v1's labels.
APP_RULE = "reports/2026-12-07-article-level-v2.json"
APP = "Classifier, the app's level lines"
PLAIN = "Classifier, mean rounded half up"
READABILITY = "Readability formula, mean rounded half up"
SET_NAMES = {
    MAIN: "Cambridge exam passages",
    SECOND: "EDIA's other texts",
}


def app_cuts() -> list[float]:
    return [float(cut) for cut in json.loads((ML_ROOT / APP_RULE).read_text())["cuts"]]


def load_texts() -> tuple[list[dict], dict]:
    """The texts split into sentences, checked against the pinned downloads
    and against the prepared file they were split from."""
    pinned = {name: entry["sha256"] for name, entry in load_manifest()["sets"].items()}
    for name in pinned:
        verify(name)
    prepared = json.loads(PREPARED_PATH.read_text(encoding="utf-8"))
    split = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    for source, path in ((prepared, PREPARED_PATH), (split, SPLIT_PATH)):
        if {name: entry["sha256"] for name, entry in source["sets"].items()} != pinned:
            raise SystemExit(f"{path.name} was made from other downloads: rerun the two commands before this one.")
    if [(t["id"], t["paragraphs"]) for t in prepared["texts"]] != [
        (t["id"], [p["text"] for p in t["paragraphs"]]) for t in split["texts"]
    ]:
        raise SystemExit("split.json does not match prepared.json: rerun pnpm exec tsx scripts/outside-texts.ts.")
    return split["texts"], prepared["stats"]


def halves(levels: np.ndarray, seed: int = SEED) -> np.ndarray:
    """True for the texts in the half that level lines are fit on: half of
    each level, drawn by a seeded shuffle, the odd one out left to the other
    half."""
    rng = np.random.default_rng(seed)
    fit = np.zeros(len(levels), dtype=bool)
    for level in sorted(set(levels.tolist())):
        members = np.flatnonzero(levels == level)
        fit[rng.permutation(members)[: len(members) // 2]] = True
    return fit


def most_common(levels: np.ndarray) -> int:
    """The most common level, the lower one on a tie."""
    counts = np.bincount(levels, minlength=max(LEVELS) + 1)
    return int(np.argmax(counts))


def rank_correlation(scores: np.ndarray, levels: np.ndarray, seed: int = SEED) -> dict[str, float]:
    """Spearman's rank correlation, with a 95% bootstrap interval over texts."""
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(RESAMPLES):
        index = rng.integers(0, len(levels), len(levels))
        values.append(spearmanr(scores[index], levels[index]).statistic)
    low, high = np.nanpercentile(values, [2.5, 97.5])
    return {"rho": float(spearmanr(scores, levels).statistic), "low": float(low), "high": float(high)}


def paired_gain(one: np.ndarray, other: np.ndarray, gold: np.ndarray, seed: int = SEED) -> dict[str, float]:
    """How many more texts `one` gets exactly right than `other`, as a share
    of the texts, with a 95% paired bootstrap interval."""
    rng = np.random.default_rng(seed)
    hits = (one == gold).astype(float) - (other == gold).astype(float)
    values = [hits[rng.integers(0, len(hits), len(hits))].mean() for _ in range(RESAMPLES)]
    low, high = np.percentile(values, [2.5, 97.5])
    return {"gain": float(hits.mean()), "low": float(low), "high": float(high)}


def scored(predicted: np.ndarray, gold: np.ndarray) -> dict:
    return {
        "agreement": agreement(predicted, gold),
        "intervals": {metric: interval(predicted, gold, metric) for metric in ("exact", "within_one")},
    }


def score_set(texts: list[dict], expected: dict[str, dict[str, np.ndarray]], cuts: list[float]) -> dict:
    ids = [text["id"] for text in texts]
    gold = np.array([text["level"] for text in texts])
    means = np.array([float(np.mean(expected[i]["classifier"])) for i in ids])
    readability_means = np.array([float(np.mean(expected[i]["readability"])) for i in ids])
    common = most_common(gold)
    predictions = {
        APP: apply_cutpoints(means, cuts),
        PLAIN: np.array([round_half_up(m) for m in means]),
        READABILITY: np.array([round_half_up(m) for m in readability_means]),
        f"Most common level ({LEVEL_NAMES[common]})": np.full(len(gold), common),
    }
    by_level = {}
    for level in sorted(set(gold.tolist())):
        members = means[gold == level]
        low, high = np.percentile(members, [10, 90])
        by_level[LEVEL_NAMES[level]] = {
            "texts": int(len(members)),
            "mean": float(members.mean()),
            "p10": float(low),
            "p90": float(high),
        }
    return {
        "texts": len(ids),
        "sentences": int(sum(len(expected[i]["classifier"]) for i in ids)),
        "scores": {name: scored(predicted, gold) for name, predicted in predictions.items()},
        "rank_correlation": {
            "classifier": rank_correlation(means, gold),
            "readability": rank_correlation(readability_means, gold),
        },
        "mean_by_level": by_level,
        "confusion_app": confusion(predictions[APP], gold),
    }


def fitted_lines(
    texts: list[dict], expected: dict[str, dict[str, np.ndarray]], cuts: list[float], v2: dict
) -> dict:
    """Lines fit on one half of the Cambridge passages, scored on the other
    half and on set v2's blind texts beside the app's lines."""
    gold = np.array([text["level"] for text in texts])
    means = np.array([float(np.mean(expected[text["id"]]["classifier"])) for text in texts])
    fit = halves(gold)
    fitted = [float(cut) for cut in fit_cutpoints(means[fit], gold[fit], gold[fit])]
    held_gold, held_means = gold[~fit], means[~fit]
    app_held, fitted_held = apply_cutpoints(held_means, cuts), apply_cutpoints(held_means, fitted)
    app_v2, fitted_v2 = apply_cutpoints(v2["means"], cuts), apply_cutpoints(v2["means"], fitted)
    return {
        "fit_texts": int(fit.sum()),
        "held_out_texts": int((~fit).sum()),
        "cuts": fitted,
        "held_out": {
            "app": scored(app_held, held_gold),
            "fitted": scored(fitted_held, held_gold),
            "gain": paired_gain(fitted_held, app_held, held_gold),
            "confusion_fitted": confusion(fitted_held, held_gold),
        },
        "set_v2": {
            "texts": int(len(v2["labels"])),
            "app": scored(app_v2, v2["labels"]),
            "fitted": scored(fitted_v2, v2["labels"]),
            "per_text": [
                {
                    "id": text_id,
                    "user": LEVEL_NAMES[int(label)],
                    "mean": round(float(mean), 3),
                    "app": LEVEL_NAMES[int(a)],
                    "fitted": LEVEL_NAMES[int(f)],
                }
                for text_id, label, mean, a, f in zip(
                    v2["ids"], v2["labels"], v2["means"], app_v2, fitted_v2, strict=True
                )
            ],
        },
    }


def set_v2_texts() -> tuple[list[dict], dict[str, int]]:
    article_set = json.loads((ML_ROOT / "data" / "article-set" / "v2.json").read_text(encoding="utf-8"))
    texts = article_set["texts"]
    labels, _, _ = read_labels(
        ML_ROOT / "data" / "article-labels" / "v2.jsonl", {t["id"] for t in texts}, "article-labels-v2"
    )
    return texts, labels


def line(name: str, entry: dict) -> str:
    values, intervals = entry["agreement"], entry["intervals"]
    exact, within = intervals["exact"], intervals["within_one"]
    return (
        f"| {name} | {percent(values['exact'])} ({percent(exact[0])}–{percent(exact[1])}) "
        f"| {percent(values['within_one'])} ({percent(within[0])}–{percent(within[1])}) "
        f"| {values['mae']:.2f} |"
    )


def table_header(gold_name: str) -> list[str]:
    return [f"| Rule | Same level as {gold_name} | Within one level | MAE |", "|---|---|---|---|"]


def confusion_table(rows: list[list[int]], gold_name: str, column_name: str) -> list[str]:
    lines = [
        f"Rows are {gold_name}, columns {column_name}.",
        "",
        "| Level | " + " | ".join(LEVEL_NAMES[level] for level in LEVELS) + " |",
        "|---|" + "---|" * len(LEVELS),
    ]
    for level, row in zip(LEVELS, rows, strict=True):
        if any(row):
            lines.append(f"| {LEVEL_NAMES[level]} | " + " | ".join(str(n) for n in row) + " |")
    return lines


def set_section(title: str, group: dict, gold_name: str) -> list[str]:
    lines = [f"## {title}", "", *table_header(gold_name)]
    lines += [line(name, entry) for name, entry in group["scores"].items()]
    rho = group["rank_correlation"]
    lines += [
        "",
        f"- Rank correlation between a text's mean sentence level and {gold_name}: "
        f"{rho['classifier']['rho']:.2f} for the classifier (95% interval {rho['classifier']['low']:.2f}–"
        f"{rho['classifier']['high']:.2f}), {rho['readability']['rho']:.2f} for the readability formula "
        f"({rho['readability']['low']:.2f}–{rho['readability']['high']:.2f}).",
        "",
        "Each level's texts by the classifier's mean sentence level (A1 = 1 … C2 = 6):",
        "",
        "| Level | Texts | Mean | 10th–90th percentile |",
        "|---|---|---|---|",
    ]
    for level, entry in group["mean_by_level"].items():
        lines.append(f"| {level} | {entry['texts']} | {entry['mean']:.2f} | {entry['p10']:.2f}–{entry['p90']:.2f} |")
    lines += ["", *confusion_table(group["confusion_app"], gold_name, "the app's level lines"), ""]
    return lines


def report(result: dict) -> str:
    stats, cuts = result["preparation"], result["app_cuts"]
    main, second, lines_ = result["sets"][MAIN], result["sets"][SECOND], result["fitted_lines"]
    sets = result["data"]
    held, v2 = lines_["held_out"], lines_["set_v2"]
    gain = held["gain"]
    out = [
        f"# CEFR classifier on whole texts levelled outside the project, {result['date']}",
        "",
        "Written by `python -I -m newslingo_ml.article_eval_outside`. Do not edit by hand; rerun it.",
        "",
        "## Setup",
        "",
        "- Main set: the Cambridge English Readability Dataset (Xia, Kochmar and Briscoe, 2016), reading passages "
        "from past papers of five Cambridge English exams, each at its exam's level (KET A2, PET B1, FCE B2, CAE C1, "
        f"CPE C2), from `{sets[MAIN]['repository']}` at revision `{sets[MAIN]['revision']}` (CC BY-NC-SA 4.0). "
        f"{main['texts']} texts after {stats[MAIN]['copies']} repeated copies were dropped.",
        "- Second set: the texts of EDIA's English CEFR set for the European Language Grid that are not Cambridge "
        f"passages, from `{sets[SECOND]['repository']}` at revision `{sets[SECOND]['revision']}` (CC BY-NC 4.0). "
        f"{stats[SECOND]['cambridge_passages']} of its texts are Cambridge passages and were left out; "
        f"{second['texts']} remain, {stats[SECOND]['plus_levels']} of them at a \"+\" level counted as its base "
        f"level. EDIA does not say who levelled them, so this set is a second check, not the main result.",
        "- Both sets are licensed for non-commercial use: they are used for comparison only, the texts stay out of "
        "git, and nothing the app uses is fit to them (`ml/datasets/outside-texts.md`).",
        f"- Preparation, fixed in the plan beforehand: titles left out ({stats[MAIN]['titles']} and "
        f"{stats[SECOND]['titles']}), headings and labels of at most eight words without closing punctuation left "
        f"out ({stats[MAIN]['heading_lines']} and {stats[SECOND]['heading_lines']} lines), sentences split as the "
        f"app splits them: {main['sentences']:,} and {second['sentences']:,} sentences.",
        f"- Classifier: the four-run average of 2026-11-19 (`{CLASSIFIER}`). The app's rule since 2026-12-07 cuts "
        "the mean of a text's sentences' expected levels at " + ", ".join(f"{c:.2f}" for c in cuts) + " "
        f"(`{APP_RULE}`); the plain rule rounds the same mean half up.",
        "- Baselines: the readability formula's sentence levels by the plain rule, and the most common level of "
        "the set.",
        f"- Intervals are 95% bootstrap intervals over texts ({RESAMPLES:,} resamples, seed {SEED}).",
        f"- This report's code is at `{result['provenance']['commit']}`"
        + (" with uncommitted changes in `ml/`" if result["provenance"]["uncommitted_changes_in_ml"] else "")
        + ".",
        "",
        *set_section("Cambridge exam passages, the main set", main, "the exam's level"),
        "## Level lines fit on half of the Cambridge passages, as evidence only",
        "",
        f"Lines fit with `newslingo_ml.ordinal.fit_cutpoints` on {lines_['fit_texts']} passages, half of each "
        f"level drawn with seed {SEED}: " + ", ".join(f"{c:.2f}" for c in lines_["cuts"]) + ". "
        "Putting them in the app would fit something it ships to non-commercial data, which the decision of "
        "2026-09-25 rules out, so that needs the user's decision.",
        "",
        f"On the other {lines_['held_out_texts']} passages:",
        "",
        *table_header("the exam's level"),
        line(APP, held["app"]),
        line("Classifier, lines fit on the other half", held["fitted"]),
        "",
        f"- Gain in exact agreement from the fitted lines: {100 * gain['gain']:+.1f} points (95% paired interval "
        f"{100 * gain['low']:+.1f} to {100 * gain['high']:+.1f}).",
        "",
        *confusion_table(held["confusion_fitted"], "the exam's level", "the fitted lines"),
        "",
        f"On the user's {v2['texts']} blind texts of set v2, which neither set of lines was fit on:",
        "",
        *table_header("the user"),
        line(APP, v2["app"]),
        line("Classifier, lines fit on the Cambridge half", v2["fitted"]),
        "",
        "| Text | User | Mean | App's lines | Fitted lines |",
        "|---|---|---|---|---|",
        *[
            f"| {row['id']} | {row['user']} | {row['mean']:.2f} | {row['app']} | {row['fitted']} |"
            for row in v2["per_text"]
        ],
        "",
        *set_section("EDIA's other texts, the second set", second, "the set's level"),
    ]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args()

    import torch

    texts, stats = load_texts()
    v2_texts, v2_labels = set_v2_texts()
    expected = sentence_expectations(texts + v2_texts)
    cuts = app_cuts()
    v2 = {
        "ids": [t["id"] for t in v2_texts],
        "labels": np.array([v2_labels[t["id"]] for t in v2_texts]),
        "means": np.array([float(np.mean(expected[t["id"]]["classifier"])) for t in v2_texts]),
    }
    by_set = {name: [text for text in texts if text["set"] == name] for name in (MAIN, SECOND)}
    result = {
        "date": args.date,
        "provenance": provenance(),
        "torch": torch.__version__,
        "classifier": CLASSIFIER,
        "app_rule": APP_RULE,
        "app_cuts": cuts,
        "data": {
            name: {key: entry[key] for key in ("repository", "revision", "sha256", "licence")}
            for name, entry in load_manifest()["sets"].items()
        },
        "preparation": stats,
        "sets": {name: score_set(group, expected, cuts) for name, group in by_set.items()},
        "fitted_lines": fitted_lines(by_set[MAIN], expected, cuts, v2),
        "per_text": [
            {
                "id": text["id"],
                "set": text["set"],
                "level": LEVEL_NAMES[text["level"]],
                "sentences": int(len(expected[text["id"]]["classifier"])),
                "mean": round(float(np.mean(expected[text["id"]]["classifier"])), 4),
                "readability_mean": round(float(np.mean(expected[text["id"]]["readability"])), 4),
            }
            for text in texts
        ],
    }
    reports = ML_ROOT / "reports"
    (reports / f"{args.date}-article-level-outside.json").write_text(json.dumps(result, indent=2) + "\n")
    (reports / f"{args.date}-article-level-outside.md").write_text(report(result) + "\n")
    print(report(result))


if __name__ == "__main__":
    main()
