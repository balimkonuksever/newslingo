"""The one test of the level separation, run once after its rule was fixed in
IMPLEMENTATION_PLAN.md (C) on 2026-12-12 from licence-clean development data.

    python -I -m newslingo_ml.outside_texts
    pnpm exec tsx scripts/outside-texts.ts
    python -I -m newslingo_ml.level_sources
    python -I -m newslingo_ml.article_eval_separation

Scores the fixed rule (newslingo_ml.level_signals.RULE, rounded half up) beside
the app's level lines and the plain rule (the mean rounded half up) with the
2026-12-10 protocol: on the Cambridge exam passages, the main set; on EDIA's
other texts; and on the user's 40 blind texts of sets v1 and v2. The other
readings developed with it are scored too, as evidence only. The rule
replaces the app's lines only if, on the Cambridge passages, it gives the
exam's level on more texts than both the app's lines and the plain rule, and
is within one level of it on at least as many as the plain rule. Writes
ml/reports/<date>-article-level-separation.md and .json.
"""

import argparse
import datetime
import json

import numpy as np

from newslingo_ml.article_eval import CLASSIFIER, MAIN as WRITTEN_FOR_SET, read_labels, round_half_up
from newslingo_ml.article_eval_outside import (
    APP_RULE,
    app_cuts,
    confusion_table,
    line,
    load_texts,
    rank_correlation,
    scored,
    table_header,
)
from newslingo_ml.article_eval import confusion
from newslingo_ml.corpus import LEVEL_NAMES, ML_ROOT
from newslingo_ml.level_signals import RULE, SHARE, readings
from newslingo_ml.ordinal import apply_cutpoints
from newslingo_ml.outside_texts import MAIN, SECOND
from newslingo_ml.sentence_eval import SEED, provenance
from newslingo_ml.vocabulary import Lexicon, profile

APP = "Classifier, the app's level lines"
PLAIN = "Classifier, mean rounded half up"
NEW = f"New rule: {RULE}, rounded half up"
SETS = ML_ROOT / "data" / "article-set"
LABELS = ML_ROOT / "data" / "article-labels"


def blind_texts() -> tuple[list[dict], np.ndarray]:
    """The user's 40 blind texts: set v1's 20 written for the set, then set
    v2's 20, each with the user's first answer."""
    texts, labels = [], []
    for version in ("v1", "v2"):
        article_set = json.loads((SETS / f"{version}.json").read_text(encoding="utf-8"))
        group = [t for t in article_set["texts"] if t.get("source", WRITTEN_FOR_SET) == WRITTEN_FOR_SET]
        first, _, _ = read_labels(
            LABELS / f"{version}.jsonl", {t["id"] for t in article_set["texts"]}, f"article-labels-{version}"
        )
        texts += group
        labels += [first[t["id"]] for t in group]
    return texts, np.array(labels)


def probabilities_of(texts: list[dict]) -> dict[str, np.ndarray]:
    from newslingo_ml.ensemble import average_probabilities
    from newslingo_ml.transformer_eval import load_model

    sentences = [s for t in texts for p in t["paragraphs"] for s in p["sentences"]]
    rows = average_probabilities(load_model(CLASSIFIER)["members"], sentences)
    result, start = {}, 0
    for text in texts:
        count = sum(len(p["sentences"]) for p in text["paragraphs"])
        result[text["id"]] = rows[start : start + count]
        start += count
    return result


def score(texts: list[dict], gold: np.ndarray, probabilities: dict, lexicon: Lexicon, cuts: list[float]) -> dict:
    profiles = {t["id"]: profile([p["text"] for p in t["paragraphs"]], lexicon) for t in texts}
    values = {
        name: np.array([reading(probabilities[t["id"]], profiles[t["id"]]) for t in texts])
        for name, reading in readings(SHARE).items()
    }
    predictions = {
        NEW: np.array([round_half_up(v) for v in values[RULE]]),
        APP: apply_cutpoints(values["mean"], cuts),
        PLAIN: np.array([round_half_up(v) for v in values["mean"]]),
    }
    evidence = {
        name: scored(np.array([round_half_up(v) for v in values[name]]), gold)
        for name in values
        if name not in (RULE, "mean")
    }
    return {
        "texts": len(texts),
        "scores": {name: scored(predicted, gold) for name, predicted in predictions.items()},
        "evidence_only": evidence,
        "rank_correlation": {name: rank_correlation(v, gold) for name, v in values.items()},
        "confusion_new": confusion(predictions[NEW], gold),
        "per_text": [
            {
                "id": t["id"],
                "level": LEVEL_NAMES[int(g)],
                **{name: round(float(v[n]), 4) for name, v in values.items()},
            }
            for n, (t, g) in enumerate(zip(texts, gold, strict=True))
        ],
    }


def adopted(main: dict) -> bool:
    """The adoption rule fixed on 2026-12-12."""
    new, app, plain = (main["scores"][name]["agreement"] for name in (NEW, APP, PLAIN))
    return new["exact"] > app["exact"] and new["exact"] > plain["exact"] and new["within_one"] >= plain["within_one"]


def evaluate(date: str) -> dict:
    import torch

    outside, stats = load_texts()
    blind, blind_gold = blind_texts()
    lexicon = Lexicon.load()
    probabilities = probabilities_of(outside + blind)
    cuts = app_cuts()
    sets = {}
    for name in (MAIN, SECOND):
        group = [t for t in outside if t["set"] == name]
        sets[name] = score(group, np.array([t["level"] for t in group]), probabilities, lexicon, cuts)
    sets["blind"] = score(blind, blind_gold, probabilities, lexicon, cuts)
    return {
        "date": date,
        "provenance": provenance(),
        "torch": torch.__version__,
        "classifier": CLASSIFIER,
        "rule": RULE,
        "share": SHARE,
        "app_rule": APP_RULE,
        "app_cuts": cuts,
        "preparation": stats,
        "sets": sets,
        "adopted": adopted(sets[MAIN]),
    }


def set_section(title: str, group: dict, gold_name: str) -> list[str]:
    lines = [f"## {title}", "", f"{group['texts']} texts.", "", *table_header(gold_name)]
    lines += [line(name, entry) for name, entry in group["scores"].items()]
    lines += ["", "Other readings developed with the rule, rounded half up, as evidence only:", ""]
    lines += [*table_header(gold_name), *[line(name, entry) for name, entry in group["evidence_only"].items()]]
    lines += ["", f"Rank correlation between each reading and {gold_name}:", ""]
    lines += ["| Reading | Rank correlation (95% interval) |", "|---|---|"]
    for name, rho in group["rank_correlation"].items():
        lines.append(f"| {name} | {rho['rho']:.2f} ({rho['low']:.2f}–{rho['high']:.2f}) |")
    lines += ["", *confusion_table(group["confusion_new"], gold_name, "the new rule"), ""]
    return lines


def report(result: dict) -> str:
    main = result["sets"][MAIN]
    new, app, plain = (main["scores"][name]["agreement"] for name in (NEW, APP, PLAIN))
    verdict = (
        "adopted: it replaces the app's level lines"
        if result["adopted"]
        else "not adopted: the app's level lines stay"
    )
    out = [
        f"# Separating the article levels: the one test, {result['date']}",
        "",
        "Written by `python -I -m newslingo_ml.article_eval_separation`. Do not edit by hand; rerun it.",
        "",
        "## Setup",
        "",
        f"- The rule fixed in the plan on 2026-12-12 before this test: {RULE}, at share {SHARE:.2f}, rounded half "
        "up (`newslingo_ml.level_signals`). Its share was set on CEFR-SP's training split and its reading chosen on "
        "the OneStopEnglish corpus (`ml/reports/2026-12-12-article-level-separation-dev.md`).",
        f"- Beside it: the app's level lines since 2026-12-07 (`{APP_RULE}`, cuts "
        + ", ".join(f"{c:.2f}" for c in result["app_cuts"])
        + ") and the plain rule, both on the mean of the sentences' expected levels under the four-run average "
        f"(`{CLASSIFIER}`).",
        "- Texts as prepared on 2026-12-10 (`ml/datasets/outside-texts.md`), and the user's 40 blind texts of sets "
        "v1 and v2 with their first answers.",
        f"- Intervals are 95% bootstrap intervals over texts (seed {SEED}).",
        f"- This report's code is at `{result['provenance']['commit']}`"
        + (" with uncommitted changes in `ml/`" if result["provenance"]["uncommitted_changes_in_ml"] else "")
        + ".",
        "",
        "## Decision",
        "",
        f"On the Cambridge passages the new rule gives the exam's level on {new['exact']:.1%} of them, against "
        f"{app['exact']:.1%} for the app's lines and {plain['exact']:.1%} for the plain rule, and is within one "
        f"level on {new['within_one']:.1%}, against the plain rule's {plain['within_one']:.1%}. By the rule fixed "
        f"beforehand it is {verdict}.",
        "",
        *set_section("Cambridge exam passages, the main set", main, "the exam's level"),
        *set_section("EDIA's other texts", result["sets"][SECOND], "the set's level"),
        *set_section("The user's 40 blind texts", result["sets"]["blind"], "the user's level"),
    ]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    reports = ML_ROOT / "reports"
    target = reports / f"{args.date}-article-level-separation.json"
    if list(reports.glob("*-article-level-separation.json")):
        raise SystemExit("The test has run already: it runs once.")
    result = evaluate(args.date)
    target.write_text(json.dumps(result, indent=2) + "\n")
    (reports / f"{args.date}-article-level-separation.md").write_text(report(result) + "\n")
    print(report(result))


if __name__ == "__main__":
    main()
