import importlib.util
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("export_labels", HERE.parent / "labelling" / "export_labels.py")
export_labels = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export_labels)


def order(version: str = "v1") -> list[dict]:
    return json.loads(export_labels.order_path(version).read_text(encoding="utf-8"))["items"]


def write_answers(folder: Path, change=None, version: str = "v1") -> None:
    folder.mkdir()
    for item in order(version):
        answer = {
            "position": item["position"],
            "text_id": item["id"],
            "level": "B1",
            "protocol": f"article-labels-{version}",
            "labeller": "u_account",
            "labelled_at": "2026-11-29T12:00:00Z",
            "seconds": 30,
        }
        if change:
            change(answer)
        (folder / f"p{item['position']:02d}.json").write_text(json.dumps(answer))


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_answers_that_follow_the_labelling_order_are_exported_as_the_owners(tmp_path, monkeypatch, version):
    write_answers(tmp_path / "labels", version=version)
    target = tmp_path / f"{version}.jsonl"
    monkeypatch.setattr(sys, "argv", ["export", str(tmp_path / "labels"), str(target)])
    export_labels.main()
    lines = [json.loads(line) for line in target.read_text().splitlines()]
    assert [line["position"] for line in lines] == sorted(item["position"] for item in order(version))
    assert {line["labeller"] for line in lines} == {"owner"}


def test_answers_for_one_set_are_refused_as_another(tmp_path):
    write_answers(tmp_path / "labels", version="v2")
    with pytest.raises(SystemExit):
        export_labels.read_answers(tmp_path / "labels", "v1")


@pytest.mark.parametrize(
    "change",
    [
        lambda answer: answer.update(text_id="another-text") if answer["position"] == 3 else None,
        lambda answer: answer.update(level="B3") if answer["position"] == 5 else None,
        lambda answer: answer.update(protocol="other") if answer["position"] == 7 else None,
        lambda answer: answer.update(labeller="u_someone_else") if answer["position"] == 9 else None,
    ],
)
def test_an_answer_that_breaks_the_protocol_stops_the_export(tmp_path, change):
    write_answers(tmp_path / "labels", change)
    with pytest.raises(SystemExit):
        export_labels.read_answers(tmp_path / "labels")


def test_a_missing_answer_stops_the_export(tmp_path):
    write_answers(tmp_path / "labels")
    (tmp_path / "labels" / "p12.json").unlink()
    with pytest.raises(SystemExit):
        export_labels.read_answers(tmp_path / "labels")


def test_existing_gold_labels_are_never_written_over(tmp_path, monkeypatch):
    write_answers(tmp_path / "labels")
    target = tmp_path / "v1.jsonl"
    target.write_text("kept\n")
    monkeypatch.setattr(sys, "argv", ["export", str(tmp_path / "labels"), str(target)])
    with pytest.raises(SystemExit):
        export_labels.main()
    assert target.read_text() == "kept\n"
