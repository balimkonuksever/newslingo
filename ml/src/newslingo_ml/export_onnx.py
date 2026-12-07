"""Exports the CEFR classifier's four runs to ONNX so Node can run them, as
fixed in IMPLEMENTATION_PLAN.md (C) on 2026-12-07.

    python -I -m newslingo_ml.export_onnx

Each member of the kept average becomes checkpoints/onnx/<run>/model.onnx,
float32, beside its checkpoint's tokenizer.json, tokenizer_config.json and
config.json; git ignores checkpoints/. A file is kept only if, on CPU, its
probabilities on the fixed sample are within 1e-4 of PyTorch's, read one
sentence at a time without padding, as the Node runner reads them. The fixed
sample is every sentence of the 46 texts of article sets v1 and v2.

Writes two committed files: models/cefr-onnx.json, the manifest Node reads
(each member's files and their SHA-256 digests, the order of the levels, the
token limit and the article rule's cut points), and
models/cefr-onnx-reference.json, PyTorch's average probabilities on CPU for
every sentence of the sample, with each text's mean expected level and level,
which the Node test compares with its own.
"""

import argparse
import datetime
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np

from newslingo_ml.article_eval import CLASSIFIER
from newslingo_ml.corpus import LEVEL_NAMES, LEVELS, ML_ROOT
from newslingo_ml.ordinal import apply_cutpoints
from newslingo_ml.sentence_eval import provenance

SETS = ML_ROOT / "data" / "article-set"
OUT = ML_ROOT / "checkpoints" / "onnx"
MANIFEST = ML_ROOT / "models" / "cefr-onnx.json"
REFERENCE = ML_ROOT / "models" / "cefr-onnx-reference.json"
# The article rule adopted on 2026-12-07: its cut points as fit on set v1.
DECISION = ML_ROOT / "reports" / "2026-12-07-article-level-v2.json"
TOLERANCE = 1e-4
OPSET = 18
BATCH = 64
FILES = ("model.onnx", "tokenizer.json", "tokenizer_config.json", "config.json")


def sample() -> list[dict]:
    """Every text of article sets v1 and v2, in order, with its sentences."""
    texts = []
    for version in ("v1", "v2"):
        data = json.loads((SETS / f"{version}.json").read_text(encoding="utf-8"))
        for text in data["texts"]:
            sentences = [s for paragraph in text["paragraphs"] for s in paragraph["sentences"]]
            texts.append({"set": version, "id": text["id"], "sentences": sentences})
    return texts


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def cut_points() -> list[float]:
    decision = json.loads(DECISION.read_text(encoding="utf-8"))
    if decision["decision"] != "adjusted":
        raise SystemExit(f"{DECISION.name} did not adopt the adjusted rule, so there are no cut points to export.")
    return [float(cut) for cut in decision["cuts"]]


def softmax(logits: np.ndarray) -> np.ndarray:
    shifted = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return shifted / shifted.sum(axis=-1, keepdims=True)


def expected_levels(probabilities: np.ndarray) -> np.ndarray:
    return probabilities @ np.arange(1, len(LEVELS) + 1)


def article_level(probabilities: np.ndarray, cuts: list[float]) -> tuple[float, int]:
    """The rule adopted on 2026-12-07: the mean of the sentences' expected
    levels, cut at the lines fit on set v1."""
    mean = float(np.mean(expected_levels(probabilities)))
    return mean, int(apply_cutpoints(np.array([mean]), cuts)[0])


def load(checkpoint: Path, **options):
    from transformers import AutoTokenizer

    from newslingo_ml.transformer import load_pretrained

    model = load_pretrained(str(checkpoint), **options)
    model.eval()
    if model.config.num_labels != len(LEVELS):
        raise SystemExit(f"{checkpoint.name} has {model.config.num_labels} outputs, not {len(LEVELS)}.")
    return AutoTokenizer.from_pretrained(checkpoint), model


def torch_probabilities(tokenizer, model, sentences: list[str], max_length: int) -> np.ndarray:
    """As transformer.predict_logits reads them, in padded batches, but on CPU."""
    import torch

    chunks = []
    with torch.no_grad():
        for start in range(0, len(sentences), BATCH):
            batch = tokenizer(
                sentences[start : start + BATCH],
                padding=True,
                truncation=True,
                max_length=max_length,
                return_tensors="pt",
            )
            chunks.append(model(**batch).logits.float().softmax(dim=-1).numpy())
    return np.concatenate(chunks)


def onnx_probabilities(path: Path, tokenizer, sentences: list[str], max_length: int) -> np.ndarray:
    """One sentence at a time and without padding, as the Node runner reads them."""
    import onnxruntime

    session = onnxruntime.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    rows = []
    for sentence in sentences:
        encoded = tokenizer(sentence, truncation=True, max_length=max_length, return_tensors="np")
        feed = {name: encoded[name].astype(np.int64) for name in ("input_ids", "attention_mask")}
        rows.append(softmax(session.run(["logits"], feed)[0])[0])
    return np.array(rows)


def export(tokenizer, model, path: Path) -> None:
    import torch

    class Logits(torch.nn.Module):
        """The classifier with plain tensors in and the logits out."""

        def __init__(self, inner):
            super().__init__()
            self.inner = inner

        def forward(self, input_ids, attention_mask):
            return self.inner(input_ids=input_ids, attention_mask=attention_mask).logits

    example = tokenizer(
        ["A short sentence.", "A second, rather longer sentence, so that the first is padded."],
        padding=True,
        return_tensors="pt",
    )
    torch.onnx.export(
        Logits(model),
        (example["input_ids"], example["attention_mask"]),
        str(path),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch", 1: "sequence"},
            "attention_mask": {0: "batch", 1: "sequence"},
            "logits": {0: "batch"},
        },
        opset_version=OPSET,
        dynamo=True,
        external_data=False,
    )


def versions() -> dict[str, str]:
    import onnx
    import onnxruntime
    import onnxscript
    import torch
    import transformers

    return {
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "onnx": onnx.__version__,
        "onnxscript": onnxscript.__version__,
        "onnxruntime": onnxruntime.__version__,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    args = parser.parse_args()

    classifier = json.loads((ML_ROOT / CLASSIFIER).read_text(encoding="utf-8"))
    cuts = cut_points()
    texts = sample()
    sentences = [sentence for text in texts for sentence in text["sentences"]]
    print(f"Fixed sample: {len(sentences)} sentences from {len(texts)} texts.")

    members, probabilities = [], []
    for member in classifier["members"]:
        run, max_length = member["run"], member["max_length"]
        checkpoint = ML_ROOT.parent / member["checkpoint"]
        target = OUT / run
        target.mkdir(parents=True, exist_ok=True)
        print(f"{run}: exporting")

        tokenizer, model = load(checkpoint)
        pytorch = torch_probabilities(tokenizer, model, sentences, max_length)
        probabilities.append(pytorch)
        del model
        # The eager attention exports as plain matrix products, which every
        # ONNX runtime runs; the reference above used the default.
        tokenizer, model = load(checkpoint, attn_implementation="eager")
        export(tokenizer, model, target / "model.onnx")
        del model
        for name in FILES[1:]:
            shutil.copyfile(checkpoint / name, target / name)

        exported = onnx_probabilities(target / "model.onnx", tokenizer, sentences, max_length)
        difference = float(np.abs(exported - pytorch).max())
        print(f"{run}: largest difference from PyTorch {difference:.2e}")
        if difference > TOLERANCE:
            (target / "model.onnx").unlink()
            raise SystemExit(f"{run}: the export differs from PyTorch by {difference:.2e}, over {TOLERANCE}; removed.")
        members.append(
            {
                "run": run,
                "directory": str(target.relative_to(ML_ROOT.parent)),
                "max_length": max_length,
                "largest_difference_from_pytorch": difference,
                "sha256": {name: sha256(target / name) for name in FILES},
            }
        )

    average = np.mean(probabilities, axis=0)
    manifest = {
        "date": args.date,
        "written_by": "python -I -m newslingo_ml.export_onnx",
        "classifier": CLASSIFIER,
        "levels": [LEVEL_NAMES[level] for level in LEVELS],
        "inputs": ["input_ids", "attention_mask"],
        "output": "logits",
        "opset": OPSET,
        "tolerance": TOLERANCE,
        "article_rule": {
            "description": "The mean of the sentences' expected levels under the average of the members' "
            "probabilities; the level is 1 plus the number of cut points at or below it.",
            "cut_points": cuts,
            "decided_in": str(DECISION.relative_to(ML_ROOT.parent)),
        },
        "members": members,
        "versions": versions(),
        "provenance": provenance(),
    }
    reference_texts, start = [], 0
    for text in texts:
        count = len(text["sentences"])
        rows = average[start : start + count]
        mean, level = article_level(rows, cuts)
        reference_texts.append(
            {
                "set": text["set"],
                "id": text["id"],
                "sentences": count,
                "probabilities": [[round(float(p), 8) for p in row] for row in rows],
                "mean": round(mean, 8),
                "level": LEVEL_NAMES[level],
            }
        )
        start += count
    reference = {
        "date": args.date,
        "written_by": "python -I -m newslingo_ml.export_onnx",
        "description": "PyTorch's average probabilities on CPU for every sentence of article sets v1 and v2, "
        "in the sets' order, with each text's mean expected level and level by the article rule.",
        "texts": reference_texts,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    REFERENCE.write_text(json.dumps(reference) + "\n", encoding="utf-8")
    print(f"Wrote {MANIFEST.relative_to(ML_ROOT)} and {REFERENCE.relative_to(ML_ROOT)}.")


if __name__ == "__main__":
    main()
