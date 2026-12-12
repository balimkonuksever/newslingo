"""Separating the article levels from licence-clean sources only, as fixed in
IMPLEMENTATION_PLAN.md (C) on 2026-12-12.

    python -I -m newslingo_ml.level_sources
    pnpm exec tsx scripts/outside-texts.ts ml/data/raw/level-sources/onestop
    python -I -m newslingo_ml.sentence_cache ml/data/raw/level-sources/onestop/split.json
    python -I -m newslingo_ml.level_separation --dev

Development uses licence-clean data only. CEFR-SP's training split sets the
share at which a body of text reaches a level: the share at which the
sentences its annotators put at A2 to C1 reach their own level by the CEFR-J
Wordlist. The OneStopEnglish corpus, whose three versions of each story say
only which is harder, measures how far apart each candidate reading puts the
three levels: across all texts, the chance that a text of the harder level
reads higher than one of the easier level (elementary against
intermediate, intermediate against advanced); how often a story's three
versions come out in order, as values and as levels rounded half up; and how
far apart the elementary and advanced versions sit on the CEFR scale. Each
reading is compared with the mean by a paired bootstrap over stories.

The rule is the reading, among those whose share the training split sets,
whose rounded levels rise from a story's elementary to its advanced version
in the most stories, provided its separation is not lower than the mean's:
the paired interval of the difference must not lie wholly below zero. The
script checks that the share and the rule it finds are the ones fixed in
newslingo_ml.level_signals. Writes
ml/reports/<date>-article-level-separation-dev.md and .json.
"""

import argparse
import datetime
import json

import numpy as np

from newslingo_ml import corpus, sentence_cache
from newslingo_ml.article_eval import CLASSIFIER, round_half_up
from newslingo_ml.corpus import LEVEL_NAMES, ML_ROOT
from newslingo_ml.level_signals import (
    ANCHOR_LEVELS,
    ANCHORED,
    RULE,
    SHARE,
    SHARES,
    anchor_error,
    anchor_share,
    anchor_table,
    readings,
)
from newslingo_ml.level_sources import SPLIT_PATH, load_manifest, load_split
from newslingo_ml.sentence_eval import SEED, provenance
from newslingo_ml.vocabulary import Lexicon, profile

ONESTOP_LEVELS = {1: "elementary", 2: "intermediate", 3: "advanced"}
PAIRS = ((1, 2), (2, 3), (1, 3))
RESAMPLES = 1000
COMPARED = ("separation", "stories_levels_rising", "spread")


def higher_chance(low: np.ndarray, high: np.ndarray) -> float:
    """The chance that a random text of the harder level reads higher than a
    random text of the easier one, ties counting half (the AUC)."""
    difference = high[:, None] - low[None, :]
    return float(np.mean(difference > 0) + 0.5 * np.mean(difference == 0))


def separation(values: np.ndarray, levels: np.ndarray, stories: list[str]) -> dict:
    """How far apart a reading puts OneStopEnglish's three levels."""
    by_story: dict[str, dict[int, float]] = {}
    for value, level, story in zip(values, levels, stories, strict=True):
        by_story.setdefault(story, {})[int(level)] = float(value)
    ordered = [v[1] < v[2] < v[3] for v in by_story.values()]
    rounded = np.array([round_half_up(v) for v in values])
    rounded_by_story: dict[str, dict[int, int]] = {}
    for value, level, story in zip(rounded, levels, stories, strict=True):
        rounded_by_story.setdefault(story, {})[int(level)] = int(value)
    chances = {f"{a}-{b}": higher_chance(values[levels == a], values[levels == b]) for a, b in PAIRS}
    means = {a: float(values[levels == a].mean()) for a in ONESTOP_LEVELS}
    return {
        "separation": (chances["1-2"] + chances["2-3"]) / 2,
        "spread": means[3] - means[1],
        "higher_chance": chances,
        "stories_in_order": float(np.mean(ordered)),
        "mean_by_level": {ONESTOP_LEVELS[a]: means[a] for a in ONESTOP_LEVELS},
        "sd_by_level": {ONESTOP_LEVELS[a]: float(values[levels == a].std()) for a in ONESTOP_LEVELS},
        "levels_by_level": {
            ONESTOP_LEVELS[a]: {
                LEVEL_NAMES[level]: int(np.sum(rounded[levels == a] == level))
                for level in LEVEL_NAMES
                if np.any(rounded[levels == a] == level)
            }
            for a in ONESTOP_LEVELS
        },
        "stories_levels_rising": float(
            np.mean([v[1] <= v[2] <= v[3] and v[1] < v[3] for v in rounded_by_story.values()])
        ),
    }


def against_mean(values: dict[str, np.ndarray], levels: np.ndarray, stories: list[str]) -> dict:
    """Each reading's difference from the mean, with a 95% paired bootstrap
    interval over stories."""
    names = sorted(set(stories))
    rows_of = {story: [n for n, s in enumerate(stories) if s == story] for story in names}
    rng = np.random.default_rng(SEED)
    draws: dict[str, dict[str, list[float]]] = {name: {m: [] for m in COMPARED} for name in values if name != "mean"}
    for _ in range(RESAMPLES):
        picked = rng.integers(0, len(names), len(names))
        rows = [row for i in picked for row in rows_of[names[i]]]
        # A story drawn twice counts as two stories.
        drawn = [f"{k}-{names[i]}" for k, i in enumerate(picked) for _ in rows_of[names[i]]]
        base = separation(values["mean"][rows], levels[rows], drawn)
        for name, entry in draws.items():
            other = separation(values[name][rows], levels[rows], drawn)
            for measure in COMPARED:
                entry[measure].append(other[measure] - base[measure])
    result = {}
    for name, entry in draws.items():
        full = separation(values[name], levels, stories)
        base = separation(values["mean"], levels, stories)
        result[name] = {
            measure: {
                "difference": full[measure] - base[measure],
                "low": float(np.percentile(entry[measure], 2.5)),
                "high": float(np.percentile(entry[measure], 97.5)),
            }
            for measure in COMPARED
        }
    return result


def choose(candidates: dict[str, dict], differences: dict[str, dict]) -> str:
    """The rule fixed in the plan: among the readings whose share the training
    split sets, the one whose rounded levels rise in the most stories, if its
    separation is not lower than the mean's."""
    eligible = [name for name in ANCHORED if differences[name]["separation"]["high"] >= 0]
    if not eligible:
        raise SystemExit("No reading whose share the training split sets separates as well as the mean.")
    return max(eligible, key=lambda name: candidates[name]["stories_levels_rising"])


def development(date: str) -> dict:
    lexicon = Lexicon.load()
    table = anchor_table(corpus.load("train"), lexicon)
    share = anchor_share(table)
    texts = load_split()
    probabilities = sentence_cache.load(SPLIT_PATH)
    profiles = {t["id"]: profile([p["text"] for p in t["paragraphs"]], lexicon) for t in texts}
    levels = np.array([t["level"] for t in texts])
    stories = [t["story"] for t in texts]

    def values_of(name: str, share_used: float) -> np.ndarray:
        reading = readings(share_used)[name]
        return np.array([reading(probabilities[t["id"]], profiles[t["id"]]) for t in texts])

    def scored(name: str, share_used: float) -> dict:
        return separation(values_of(name, share_used), levels, stories)

    values = {name: values_of(name, share) for name in readings(share)}
    candidates = {name: separation(v, levels, stories) for name, v in values.items()}
    differences = against_mean(values, levels, stories)
    chosen = choose(candidates, differences)
    if (share, chosen) != (SHARE, RULE):
        raise SystemExit(
            f"Development finds share {share:.2f} and rule {chosen!r}, but level_signals fixes "
            f"{SHARE:.2f} and {RULE!r}: the plan and the code disagree."
        )
    sensitivity = {
        name: {f"{s:.2f}": scored(name, s)["separation"] for s in SHARES[::5] + (share,)}
        for name in readings(share)
        if name != "mean"
    }
    words_profiles = list(profiles.values())
    return {
        "date": date,
        "provenance": provenance(),
        "classifier": CLASSIFIER,
        "sources": {
            name: {k: v for k, v in entry.items() if k in ("version", "url", "repository", "revision", "sha256")}
            for name, entry in load_manifest()["sources"].items()
        },
        "lexicon_headwords": len(lexicon.levels),
        "anchor": {
            "share": share,
            "levels": {f"{s:.2f}": {LEVEL_NAMES[k]: v for k, v in row.items()} for s, row in table.items()},
            "errors": {f"{s:.2f}": anchor_error(row) for s, row in table.items()},
        },
        "onestop": {
            "texts": len(texts),
            "stories": len(set(stories)),
            "sentences": int(sum(len(v) for v in probabilities.values())),
            "running_words": int(sum(p.words for p in words_profiles)),
            "names_left_out": int(sum(p.names for p in words_profiles)),
            "candidates": candidates,
            "against_mean": differences,
            "chosen": chosen,
            "sensitivity": sensitivity,
        },
    }


def dev_report(result: dict) -> str:
    anchor, onestop = result["anchor"], result["onestop"]
    share = anchor["share"]
    out = [
        f"# Separating the article levels: development on licence-clean data, {result['date']}",
        "",
        "Written by `python -I -m newslingo_ml.level_separation --dev`. Do not edit by hand; rerun it.",
        "",
        "No exam text and none of the user's labels was read. The sources are pinned in "
        "`ml/data/level-sources.json` (card: `ml/datasets/level-sources.md`).",
        "",
        "## The share, from CEFR-SP's training split",
        "",
        "A reader at a level knows the words at or below it. For each share, the words level of the training "
        "sentences an annotator put at each level, pooled, each sentence once under each annotator's level "
        f"({result['lexicon_headwords']:,} single-word CEFR-J headwords). The share chosen is the one at which "
        "A2 to C1 land closest to their own level.",
        "",
        "| Share | " + " | ".join(LEVEL_NAMES[level] for level in ANCHOR_LEVELS) + " | Mean distance |",
        "|---|" + "---|" * (len(ANCHOR_LEVELS) + 1),
    ]
    for key, row in anchor["levels"].items():
        mark = " (chosen)" if float(key) == share else ""
        out.append(
            f"| {key}{mark} | "
            + " | ".join(f"{row[LEVEL_NAMES[level]]:.2f}" for level in ANCHOR_LEVELS)
            + f" | {anchor['errors'][key]:.3f} |"
        )
    out += [
        "",
        "## OneStopEnglish",
        "",
        f"{onestop['texts']} texts, {onestop['stories']} stories at three levels, {onestop['sentences']:,} "
        f"sentences and {onestop['running_words']:,} running words ({onestop['names_left_out']:,} names left out). "
        f"Each reading at share {share:.2f}. Separation is the mean of the chance that an intermediate text reads "
        "higher than an elementary one and that an advanced text reads higher than an intermediate one, across "
        "all texts; 0.5 is no separation.",
        "",
        "| Reading | Separation | Elem. < int. | Int. < adv. | Stories in order | Mean: elem. / int. / adv. "
        "| Spread | Rounded levels rising |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, entry in onestop["candidates"].items():
        means = entry["mean_by_level"]
        out.append(
            f"| {name} | {entry['separation']:.3f} | {entry['higher_chance']['1-2']:.3f} "
            f"| {entry['higher_chance']['2-3']:.3f} | {100 * entry['stories_in_order']:.0f}% "
            f"| {means['elementary']:.2f} / {means['intermediate']:.2f} / {means['advanced']:.2f} "
            f"| {entry['spread']:.2f} | {100 * entry['stories_levels_rising']:.0f}% |"
        )
    out += [
        "",
        "Spread is how far the advanced versions sit above the elementary ones on average, in levels. Rounded "
        "levels rising is the share of stories whose levels, rounded half up, never fall from elementary to "
        "advanced and end higher than they start.",
        "",
        f"Difference from the mean, with 95% paired bootstrap intervals over stories ({RESAMPLES:,} resamples, "
        f"seed {SEED}):",
        "",
        "| Reading | Separation | Rounded levels rising | Spread |",
        "|---|---|---|---|",
    ]
    for name, entry in onestop["against_mean"].items():
        cells = []
        for measure, scale, digits in (("separation", 1, 3), ("stories_levels_rising", 100, 0), ("spread", 1, 2)):
            d = entry[measure]
            unit = (" point" if round(abs(scale * d["difference"])) == 1 else " points") if scale == 100 else ""
            cells.append(
                f"{scale * d['difference']:+.{digits}f}{unit} ({scale * d['low']:+.{digits}f} to "
                f"{scale * d['high']:+.{digits}f})"
            )
        out.append(f"| {name} | " + " | ".join(cells) + " |")
    out += [
        "",
        f"Chosen by the rule fixed in the plan: **{onestop['chosen']}**, at share {share:.2f}. Only "
        + " and ".join(f"\"{name}\"" for name in ANCHORED)
        + " have a share the training split sets; the sentences readings borrow it and are evidence only.",
    ]
    out += ["", "Levels after rounding half up, by OneStopEnglish level:", ""]
    for name, entry in onestop["candidates"].items():
        cells = "; ".join(
            f"{level}: " + ", ".join(f"{k} {v}" for k, v in counts.items())
            for level, counts in entry["levels_by_level"].items()
        )
        out.append(f"- {name}: {cells}")
    out += ["", "Separation at other shares:", "", "| Reading | " + " | ".join(next(iter(onestop["sensitivity"].values()))) + " |"]
    out.append("|---|" + "---|" * len(next(iter(onestop["sensitivity"].values()))))
    for name, row in onestop["sensitivity"].items():
        out.append(f"| {name} | " + " | ".join(f"{v:.3f}" for v in row.values()) + " |")
    out += [
        "",
        f"This report's code is at `{result['provenance']['commit']}`"
        + (" with uncommitted changes in `ml/`" if result["provenance"]["uncommitted_changes_in_ml"] else "")
        + ".",
    ]
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dev", action="store_true", help="development on licence-clean data only")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args()
    if not args.dev:
        raise SystemExit("Only --dev exists until the candidates are fixed in the plan.")
    result = development(args.date)
    reports = ML_ROOT / "reports"
    (reports / f"{args.date}-article-level-separation-dev.json").write_text(json.dumps(result, indent=2) + "\n")
    (reports / f"{args.date}-article-level-separation-dev.md").write_text(dev_report(result) + "\n")
    print(dev_report(result))


if __name__ == "__main__":
    main()
