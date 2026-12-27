"""Builds a private labelling page of the article-level check (milestone C)
from its template and a committed labelling order.

    python -I labelling/build_page.py data/article-set/v2-labelling.json OUT.html

The page shows every text of the labelling order once in its seeded order,
then a few again, and saves one level per text to the artifact's own store,
which only the artifact's owner may write. It never receives the levels the
texts were written for. The built page is published as a private Claude
artifact; its answers are copied into ml/data/article-labels/. Set v1's page
was built from this template as it stood at commit 9de4d8b.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "level-check.html"


def build(data: Path) -> str:
    labelling = json.loads(data.read_text(encoding="utf-8"))
    if "intended" in json.dumps(labelling):
        raise SystemExit("The labelling data must never carry the levels the texts were written for.")
    # Every < is escaped, so the JSON can sit inside a <script> tag.
    payload = json.dumps(labelling, ensure_ascii=False).replace("<", "\\u003c")
    page = TEMPLATE.read_text(encoding="utf-8")
    if page.count("__LABELLING_JSON__") != 1:
        raise SystemExit("The template must hold the data placeholder exactly once.")
    page = page.replace("__LABELLING_JSON__", payload)
    number = labelling["protocol"].rsplit("-v", 1)[1]
    title = "Newslingo Level Check" + ("" if number == "1" else f" {number}")
    page = page.replace("__PAGE_TITLE__", title)
    return page.replace("__TEXT_COUNT__", str(len(labelling["items"])))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    Path(sys.argv[2]).write_text(build(Path(sys.argv[1])), encoding="utf-8")
