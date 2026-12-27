"""The classifier's sentence probabilities for a split file, computed once and
kept beside it, so development can run again without the model.

    python -I -m newslingo_ml.sentence_cache ml/data/raw/level-sources/onestop/split.json

The cache records the digest of the split file it was made from and the
classifier it used, and is refused if either has changed.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from newslingo_ml.article_eval import CLASSIFIER


def cache_path(split_path: Path) -> Path:
    return split_path.with_name(split_path.stem + "-classifier.npz")


def sentences_of(texts: list[dict]) -> list[str]:
    return [s for text in texts for paragraph in text["paragraphs"] for s in paragraph["sentences"]]


def compute(split_path: Path) -> Path:
    from newslingo_ml.ensemble import average_probabilities
    from newslingo_ml.transformer_eval import load_model

    data = split_path.read_bytes()
    texts = json.loads(data)["texts"]
    probabilities = average_probabilities(load_model(CLASSIFIER)["members"], sentences_of(texts))
    target = cache_path(split_path)
    np.savez_compressed(
        target,
        probabilities=probabilities.astype(np.float64),
        split_sha256=hashlib.sha256(data).hexdigest(),
        classifier=CLASSIFIER,
    )
    return target


def load(split_path: Path) -> dict[str, np.ndarray]:
    """Each text's sentence probabilities over A1–C2, rows in sentence order."""
    data = split_path.read_bytes()
    cached = np.load(cache_path(split_path))
    if str(cached["split_sha256"]) != hashlib.sha256(data).hexdigest() or str(cached["classifier"]) != CLASSIFIER:
        raise SystemExit(f"{cache_path(split_path).name} is out of date: rerun newslingo_ml.sentence_cache.")
    probabilities = cached["probabilities"]
    texts = json.loads(data)["texts"]
    result, start = {}, 0
    for text in texts:
        count = sum(len(paragraph["sentences"]) for paragraph in text["paragraphs"])
        result[text["id"]] = probabilities[start : start + count]
        start += count
    if start != len(probabilities):
        raise SystemExit(f"{cache_path(split_path).name} has {len(probabilities)} rows, expected {start}.")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("split", type=Path)
    args = parser.parse_args()
    print(f"Wrote {compute(args.split.resolve())}")


if __name__ == "__main__":
    main()
