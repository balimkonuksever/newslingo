"""The licence-clean sources for separating article levels: download, digest
check and preparation (IMPLEMENTATION_PLAN.md, C, fixed on 2026-12-12).

    python -I -m newslingo_ml.level_sources
    pnpm exec tsx scripts/outside-texts.ts ml/data/raw/level-sources/onestop

The manifest in ml/data/level-sources.json pins each source and its digest,
and every read checks it:

- the CEFR-J Wordlist, version 1.6, from its official download page: English
  headwords with a part of speech and a level from A1 to B2, usable for
  research and commercial purposes with an acknowledgement;
- the OneStopEnglish corpus at a pinned commit: 189 news stories, each
  rewritten by teachers at elementary, intermediate and advanced level, under
  CC BY-SA 4.0. Its levels say only which version of a story is harder.

Both stay out of git in ml/data/raw/level-sources/. Preparation writes the
corpus's texts as paragraphs to onestop/prepared.json, which
scripts/outside-texts.ts splits into sentences as the app does.
"""

import hashlib
import io
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from newslingo_ml.corpus import LEVEL_NAMES, ML_ROOT
from newslingo_ml.outside_texts import is_heading

MANIFEST_PATH = ML_ROOT / "data" / "level-sources.json"
RAW_DIR = ML_ROOT / "data" / "raw" / "level-sources"
WORDLIST = "cefrj"
ONESTOP = "onestop"
ONESTOP_DIR = RAW_DIR / ONESTOP
PREPARED_PATH = ONESTOP_DIR / "prepared.json"
SPLIT_PATH = ONESTOP_DIR / "split.json"
LEVEL_OF = {name: level for level, name in LEVEL_NAMES.items()}
SHEET = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
RELATIONSHIP = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
# Left by the corpus's conversion from PDF: "ofﬁce" for "office".
LIGATURES = str.maketrans({"ﬁ": "fi", "ﬂ": "fl"})


def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text())


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def wordlist_path() -> Path:
    entry = load_manifest()["sources"][WORDLIST]
    return RAW_DIR / WORDLIST / Path(urllib.parse.urlparse(entry["url"]).path).name


def onestop_files() -> list[tuple[int, str]]:
    """Each OneStopEnglish text as (reading level, path in the repository),
    from the listing pinned in the manifest."""
    entry = load_manifest()["sources"][ONESTOP]
    listing = json.loads((ML_ROOT / entry["listing"]).read_text())
    return [(int(level), path) for level, paths in listing.items() for path in paths]


def onestop_path(path: str) -> Path:
    return ONESTOP_DIR / "texts" / path


def onestop_digest() -> str:
    """One digest for the whole corpus: each file's path and SHA-256, sorted."""
    lines = []
    for _, path in sorted(onestop_files(), key=lambda item: item[1]):
        target = onestop_path(path)
        if not target.exists():
            raise FileNotFoundError(f"{target} is missing: run python -I -m newslingo_ml.level_sources")
        lines.append(f"{path}\t{sha256(target.read_bytes())}\n")
    return sha256("".join(lines).encode())


def verify(name: str) -> None:
    entry = load_manifest()["sources"][name]
    if name == WORDLIST:
        path = wordlist_path()
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing: run python -I -m newslingo_ml.level_sources")
        digest = sha256(path.read_bytes())
    else:
        digest = onestop_digest()
    if digest != entry["sha256"]:
        raise ValueError(f"{name} has digest {digest}, expected {entry['sha256']}")


def download(url: str) -> bytes:
    import ssl

    import truststore

    # python.org's Python ships without root certificates; the system's are used instead.
    context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    with urllib.request.urlopen(url, timeout=60, context=context) as response:
        return response.read()


def fetch() -> None:
    """Download anything missing at its pinned version, then check every digest."""
    manifest = load_manifest()["sources"]
    target = wordlist_path()
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(download(manifest[WORDLIST]["url"]))
    verify(WORDLIST)
    entry = manifest[ONESTOP]
    for _, path in onestop_files():
        local = onestop_path(path)
        if not local.exists():
            local.parent.mkdir(parents=True, exist_ok=True)
            url = (
                f"https://raw.githubusercontent.com/{entry['repository']}/{entry['revision']}/"
                + urllib.parse.quote(path)
            )
            local.write_bytes(download(url))
    verify(ONESTOP)
    print("Both sources match their recorded digests.")


def _sheet_rows(workbook: zipfile.ZipFile, name: str) -> list[dict[str, str]]:
    """A worksheet's rows as {column letter: text}, read without a spreadsheet
    library: the workbook holds text cells only."""
    strings = [
        "".join(t.text or "" for t in item.iter(f"{SHEET}t"))
        for item in ET.fromstring(workbook.read("xl/sharedStrings.xml"))
    ]
    targets = {
        rel.attrib["Id"]: rel.attrib["Target"]
        for rel in ET.fromstring(workbook.read("xl/_rels/workbook.xml.rels"))
    }
    sheets = {
        sheet.attrib["name"]: targets[sheet.attrib[RELATIONSHIP]]
        for sheet in ET.fromstring(workbook.read("xl/workbook.xml")).iter(f"{SHEET}sheet")
    }
    rows = []
    for row in ET.fromstring(workbook.read(f"xl/{sheets[name]}")).iter(f"{SHEET}row"):
        cells = {}
        for cell in row.iter(f"{SHEET}c"):
            value = cell.find(f"{SHEET}v")
            if value is None or value.text is None:
                continue
            column = re.match(r"[A-Z]+", cell.attrib["r"]).group()
            cells[column] = strings[int(value.text)] if cell.attrib.get("t") == "s" else value.text
        rows.append(cells)
    return rows


def load_wordlist() -> list[dict[str, str]]:
    """The CEFR-J entries as published: headword, part of speech and level,
    one row per spelling."""
    verify(WORDLIST)
    entry = load_manifest()["sources"][WORDLIST]
    with zipfile.ZipFile(wordlist_path()) as archive:
        workbook = zipfile.ZipFile(io.BytesIO(archive.read(entry["member"])))
    rows = _sheet_rows(workbook, entry["sheet"])
    header, body = rows[0], rows[1:]
    if [header.get(c) for c in "ABC"] != ["headword", "pos", "CEFR"]:
        raise ValueError(f"unexpected header in {entry['sheet']}: {header}")
    entries = [{"headword": r["A"].strip(), "pos": r.get("B", "").strip(), "level": r["C"].strip()} for r in body]
    if len(entries) != entry["entries"]:
        raise ValueError(f"{entry['sheet']} has {len(entries)} entries, expected {entry['entries']}")
    if {e["level"] for e in entries} != {"A1", "A2", "B1", "B2"}:
        raise ValueError("the word list has levels other than A1–B2")
    return entries


def story_of(path: str) -> str:
    """A text's story, from its file name: "Amazon-ele.txt" is "Amazon"."""
    return re.sub(r"-(ele|int|adv)\.txt$", "", Path(path).name).strip()


def prepare() -> dict:
    """Every OneStopEnglish text as paragraphs, by the exam texts' rule of
    2026-12-10: every non-empty line is a paragraph, except a heading or
    label (at most eight words, no closing punctuation), such as the word
    "Intermediate" that opens each intermediate text. The byte order mark and
    the PDF ligatures are undone. A text's reading level is 1 (elementary),
    2 (intermediate) or 3 (advanced), not a CEFR level."""
    verify(ONESTOP)
    texts = []
    headings = 0
    for level, path in onestop_files():
        raw = onestop_path(path).read_bytes().decode("utf-8-sig").translate(LIGATURES)
        lines = [line.strip() for line in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
        kept = [line for line in lines if line and not is_heading(line)]
        headings += sum(1 for line in lines if line and is_heading(line))
        story = story_of(path)
        texts.append({"id": f"onestop-{level}-{story}", "set": ONESTOP, "level": level, "story": story, "paragraphs": kept})
    stories: dict[str, set[int]] = {}
    for text in texts:
        stories.setdefault(text["story"], set()).add(text["level"])
    incomplete = sorted(story for story, levels in stories.items() if levels != {1, 2, 3})
    if incomplete:
        raise ValueError(f"stories without all three versions: {incomplete[:5]}")
    entry = load_manifest()["sources"][ONESTOP]
    return {
        "sets": {ONESTOP: {key: entry[key] for key in ("repository", "revision", "sha256")}},
        "stats": {"texts": len(texts), "heading_lines": headings},
        "texts": texts,
    }


def load_split() -> list[dict]:
    """The prepared texts split into sentences, checked against the pinned
    corpus and against the prepared file they were split from."""
    prepared = json.loads(PREPARED_PATH.read_text(encoding="utf-8"))
    split = json.loads(SPLIT_PATH.read_text(encoding="utf-8"))
    pinned = load_manifest()["sources"][ONESTOP]["sha256"]
    for source, path in ((prepared, PREPARED_PATH), (split, SPLIT_PATH)):
        if source["sets"][ONESTOP]["sha256"] != pinned:
            raise SystemExit(f"{path.name} was made from another download: rerun the two commands.")
    if [(t["id"], t["paragraphs"]) for t in prepared["texts"]] != [
        (t["id"], [p["text"] for p in t["paragraphs"]]) for t in split["texts"]
    ]:
        raise SystemExit("split.json does not match prepared.json: rerun scripts/outside-texts.ts.")
    stories = {text["id"]: text["story"] for text in prepared["texts"]}
    return [{**text, "story": stories[text["id"]]} for text in split["texts"]]


def main() -> None:
    fetch()
    entries = load_wordlist()
    print(f"{WORDLIST}: {len(entries)} entries")
    prepared = prepare()
    PREPARED_PATH.write_text(json.dumps(prepared, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{ONESTOP}: {json.dumps(prepared['stats'])}")
    print(
        f"Wrote {PREPARED_PATH.relative_to(ML_ROOT)}; next: "
        "pnpm exec tsx scripts/outside-texts.ts ml/data/raw/level-sources/onestop"
    )


if __name__ == "__main__":
    main()
