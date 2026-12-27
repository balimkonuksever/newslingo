"""Turns the labelling page's saved answers into the gold labels file.

    python -I labelling/export_labels.py <exported folder> [data/article-labels/<version>.jsonl]

The folder holds one JSON file per answer, `p01.json` and on, each the data
of one document in the labelling page's store (collection `labels`), as
Claude's artifact tools return it. The set comes from the labels file's
name (v1 unless given). Each
answer must be the text that set's labelling order showed at its position,
under protocol article-labels-<version>, with a level from A1 to C2, all from
one labeller. The opaque account id is replaced by "owner": the
page lets only the artifact's owner, the repository's owner, save answers.

Gold labels are never edited or regenerated, so this refuses to write over
an existing file; a correction is a new label in a new version.
"""

import json
import sys
from pathlib import Path

ML = Path(__file__).resolve().parent.parent
LEVELS = ("A1", "A2", "B1", "B2", "C1", "C2")
FIELDS = ("position", "text_id", "level", "protocol", "labeller", "labelled_at", "seconds")


def order_path(version: str) -> Path:
    return ML / "data" / "article-set" / f"{version}-labelling.json"


def read_answers(folder: Path, version: str = "v1") -> list[dict]:
    protocol = f"article-labels-{version}"
    labelling = json.loads(order_path(version).read_text(encoding="utf-8"))
    if labelling["protocol"] != protocol:
        raise SystemExit(f"Set {version}'s labelling order is under {labelling['protocol']}, not {protocol}.")
    order = {item["position"]: item["id"] for item in labelling["items"]}
    answers = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.json"))]
    problems = []
    for answer in answers:
        position = answer.get("position")
        if order.get(position) != answer.get("text_id"):
            problems.append(f"position {position}: {answer.get('text_id')} is not the text shown there")
        if answer.get("protocol") != protocol:
            problems.append(f"position {position}: protocol {answer.get('protocol')}")
        if answer.get("level") not in LEVELS:
            problems.append(f"position {position}: level {answer.get('level')}")
    positions = sorted(answer.get("position") for answer in answers)
    if positions != sorted(order):
        problems.append(f"answers for positions {positions}, expected {sorted(order)}")
    if len({answer.get("labeller") for answer in answers}) != 1:
        problems.append("the answers come from more than one labeller")
    if problems:
        raise SystemExit("Not exported:\n" + "\n".join(problems))
    return sorted(answers, key=lambda answer: answer["position"])


def main() -> None:
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    folder = Path(sys.argv[1])
    target = ML / (sys.argv[2] if len(sys.argv) == 3 else "data/article-labels/v1.jsonl")
    if target.exists():
        raise SystemExit(f"{target} exists: gold labels are never regenerated.")
    answers = read_answers(folder, target.stem)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({**{field: answer[field] for field in FIELDS}, "labeller": "owner"}) for answer in answers]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {len(lines)} labels to {target}.")


if __name__ == "__main__":
    main()
