"""Whole English texts levelled outside Newslingo, for comparison only:
download, digest check and preparation.

    python -I -m newslingo_ml.outside_texts

The manifest in ml/data/outside-texts.json pins each set's revision and file
digest, and every read checks the digest. The Cambridge English Readability
Dataset is the main set: reading passages from five Cambridge English exams,
each at its exam's level. EDIA's English CEFR texts for the European
Language Grid are a second set, without the texts that are Cambridge
passages again. Both are non-commercial, so the texts stay out of git and
nothing the app ships is fit to them (IMPLEMENTATION_PLAN.md, C, 2026-12-10).

Preparation follows the rules fixed in the plan before any text was scored:
the title line and short lines without closing punctuation (headings and
labels) are left out, every other line is a paragraph, a "+" level counts as
its base level, and a text found more than once in a set is kept once, or
not at all if its copies' levels differ. Writes
ml/data/raw/outside-texts/prepared.json, which scripts/outside-texts.ts
splits into sentences as the app does.
"""

import hashlib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

from newslingo_ml.corpus import LEVEL_NAMES, ML_ROOT

MANIFEST_PATH = ML_ROOT / "data" / "outside-texts.json"
RAW_DIR = ML_ROOT / "data" / "raw" / "outside-texts"
PREPARED_PATH = RAW_DIR / "prepared.json"
SPLIT_PATH = RAW_DIR / "split.json"
LEVEL_OF = {name: level for level, name in LEVEL_NAMES.items()}
MAIN = "cambridge"
SECOND = "elg"
HEADING_WORDS = 8
RUN_WORDS = 8
# A line that ends in one of these, closing quotes and brackets aside, is prose.
CLOSED = re.compile(r"[.!?…][\"'”’)\]]*$")


def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text())


def raw_path(name: str) -> Path:
    return RAW_DIR / name / load_manifest()["sets"][name]["path"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch() -> None:
    """Download any missing file at its pinned revision, then check every digest."""
    import ssl

    import truststore

    # python.org's Python ships without root certificates; the system's are used instead.
    context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    for name, entry in load_manifest()["sets"].items():
        target = raw_path(name)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            url = (
                f"https://huggingface.co/datasets/{entry['repository']}/resolve/"
                f"{entry['revision']}/{entry['path']}"
            )
            with urllib.request.urlopen(url, timeout=60, context=context) as response:
                target.write_bytes(response.read())
        verify(name)
        print(f"{name}: {target.name} matches its recorded digest")


def verify(name: str) -> Path:
    entry = load_manifest()["sets"][name]
    path = raw_path(name)
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run python -I -m newslingo_ml.outside_texts")
    digest = sha256(path)
    if digest != entry["sha256"]:
        raise ValueError(f"{path.name} has digest {digest}, expected {entry['sha256']}")
    return path


def load_records(name: str) -> list[dict]:
    """A set's records as published: title, cefr_level and text, among others."""
    records = json.loads(verify(name).read_text(encoding="utf-8"))
    expected = load_manifest()["sets"][name]["records"]
    if len(records) != expected:
        raise ValueError(f"{name} has {len(records)} records, expected {expected}")
    for number, record in enumerate(records, 1):
        if not all(isinstance(record.get(field), str) for field in ("title", "cefr_level", "text")):
            raise ValueError(f"{name} record {number} lacks a title, a level or a text")
    return records


def base_level(name: str) -> int:
    """A level from 1 (A1) to 6 (C2). B1+ counts as B1: the CEFR places plus
    levels inside their base level."""
    level = LEVEL_OF.get(name.strip().removesuffix("+"))
    if level is None:
        raise ValueError(f"unknown level {name!r}")
    return level


def is_heading(line: str) -> bool:
    """A short line that does not end like a sentence: a heading, a memo's
    "To:" line, an option letter."""
    return len(line.split()) <= HEADING_WORDS and not CLOSED.search(line)


def paragraphs(text: str) -> tuple[str | None, list[str], int]:
    """A text's title, if its first line is followed by a blank line; its
    paragraphs, one per remaining non-empty line that is not a heading; and
    how many heading lines were left out."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    title = None
    if len(lines) > 1 and lines[0].strip() and not lines[1].strip():
        title, lines = lines[0].strip(), lines[1:]
    kept: list[str] = []
    headings = 0
    for line in (line.strip() for line in lines):
        if not line:
            continue
        if is_heading(line):
            headings += 1
        else:
            kept.append(line)
    return title, kept, headings


def normalized(text: str) -> str:
    """A text with its spacing and letter case ignored."""
    return re.sub(r"\s+", " ", text).strip().lower()


def runs(text: str, size: int = RUN_WORDS) -> set[str]:
    """Every run of `size` consecutive words in a text."""
    words = normalized(text).split()
    return {" ".join(words[start : start + size]) for start in range(len(words) - size + 1)}


def shares_most_runs(one: set[str], other: set[str]) -> bool:
    """At least half of the shorter text's runs appear in the other."""
    if not one or not other:
        return False
    return len(one & other) >= min(len(one), len(other)) / 2


def deduplicated(records: list[dict]) -> tuple[list[dict], int, int]:
    """Each text once, in the order first seen; a text whose copies carry
    different levels is dropped. Also returns how many extra copies were
    dropped and how many texts were dropped for conflicting levels."""
    groups: dict[str, list[dict]] = {}
    for record in records:
        groups.setdefault(normalized(record["text"]), []).append(record)
    kept: list[dict] = []
    copies = conflicts = 0
    for group in groups.values():
        if len({base_level(record["cefr_level"]) for record in group}) > 1:
            conflicts += 1
            continue
        kept.append(group[0])
        copies += len(group) - 1
    return kept, copies, conflicts


def text_id(name: str, record: dict) -> str:
    stem = Path(record["title"]).stem
    # Cambridge numbers its passages within each level; EDIA names each text uniquely.
    return f"{name}-{record['cefr_level']}-{stem}" if name == MAIN else f"{name}-{stem}"


def prepare() -> dict:
    """Both sets' texts as the plan's rules prepare them, with counts of what
    each rule left out."""
    cambridge_records = load_records(MAIN)
    cambridge, cambridge_copies, cambridge_conflicts = deduplicated(cambridge_records)
    second, second_copies, second_conflicts = deduplicated(load_records(SECOND))
    passages = [runs(record["text"]) for record in cambridge_records]
    second_only = [r for r in second if not any(shares_most_runs(runs(r["text"]), p) for p in passages)]

    texts: list[dict] = []
    stats: dict[str, dict] = {}
    for name, records, copies, conflicts in (
        (MAIN, cambridge, cambridge_copies, cambridge_conflicts),
        (SECOND, second_only, second_copies, second_conflicts),
    ):
        counts = Counter(copies=copies, conflicting_levels=conflicts)
        if name == SECOND:
            counts["cambridge_passages"] = len(second) - len(second_only)
        for record in records:
            title, kept, headings = paragraphs(record["text"])
            counts["titles"] += title is not None
            counts["heading_lines"] += headings
            if not kept:
                counts["empty"] += 1
                continue
            counts["plus_levels"] += record["cefr_level"].strip().endswith("+")
            texts.append(
                {
                    "id": text_id(name, record),
                    "set": name,
                    "level": base_level(record["cefr_level"]),
                    "level_given": record["cefr_level"],
                    "title": title,
                    "paragraphs": kept,
                }
            )
        kept_levels = Counter(text["level"] for text in texts if text["set"] == name)
        stats[name] = {
            **counts,
            "texts": sum(kept_levels.values()),
            "levels": {LEVEL_NAMES[level]: kept_levels[level] for level in sorted(kept_levels)},
        }
    repeated = [ident for ident, n in Counter(text["id"] for text in texts).items() if n > 1]
    if repeated:
        raise ValueError(f"text ids are not unique: {', '.join(repeated[:5])}")
    sets = {
        name: {key: entry[key] for key in ("repository", "revision", "sha256")}
        for name, entry in load_manifest()["sets"].items()
    }
    return {"sets": sets, "stats": stats, "texts": texts}


def main() -> None:
    fetch()
    prepared = prepare()
    PREPARED_PATH.write_text(json.dumps(prepared, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, stats in prepared["stats"].items():
        print(f"{name}: {json.dumps(stats)}")
    print(f"Wrote {PREPARED_PATH.relative_to(ML_ROOT)}; next: pnpm exec tsx scripts/outside-texts.ts")


if __name__ == "__main__":
    main()
