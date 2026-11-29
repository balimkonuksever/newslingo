"""Builds the private labelling page of the article-level check (milestone C)
from its template and the committed labelling data.

    python -I labelling/build_page.py OUT.html

The page shows every text of ml/data/article-set/v1-labelling.json once in
its seeded order, then six again, and saves one level per text to the
artifact's own store, which only the artifact's owner may write. It never
receives the levels the texts were written for. The built page is published
as a private Claude artifact; its answers are copied into
ml/data/article-labels/.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "level-check.html"
DATA = HERE.parent / "data" / "article-set" / "v1-labelling.json"


def build() -> str:
    labelling = json.loads(DATA.read_text(encoding="utf-8"))
    if "intended" in json.dumps(labelling):
        raise SystemExit("The labelling data must never carry the levels the texts were written for.")
    # Every < is escaped, so the JSON can sit inside a <script> tag.
    payload = json.dumps(labelling, ensure_ascii=False).replace("<", "\\u003c")
    page = TEMPLATE.read_text(encoding="utf-8")
    if page.count("__LABELLING_JSON__") != 1:
        raise SystemExit("The template must hold the data placeholder exactly once.")
    return page.replace("__LABELLING_JSON__", payload)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    Path(sys.argv[1]).write_text(build(), encoding="utf-8")
