from __future__ import annotations

from pathlib import Path

from eval import run_eval


def test_run_uses_requested_frozen_split(monkeypatch, tmp_path: Path) -> None:
    loaded_paths: list[Path] = []

    def fake_load_jsonl(path: Path, split_name: str):
        loaded_paths.append(path)
        assert split_name == "held_out"
        return []

    monkeypatch.setattr(run_eval, "load_jsonl", fake_load_jsonl)
    monkeypatch.setattr(run_eval, "_active_index_matches", lambda *args: True)
    monkeypatch.setattr(
        run_eval,
        "_corpus_snapshot",
        lambda: {
            "active_document_count": 0,
            "by_corpus": {},
            "synthetic_fixture_count": 0,
            "note": "test fixture",
        },
    )
    monkeypatch.setattr(run_eval, "REPORT_DIR", tmp_path)

    report = run_eval.run(
        retrieval_modes=("bm25",),
        chunking_strategies=("fixed",),
        split="held_out",
    )

    assert loaded_paths == [run_eval.EVAL_DATA_DIR / "held_out.jsonl"]
    assert report["split"] == "held_out"
    assert (tmp_path / f"held_out-comparison-{report['report_id']}.json").is_file()
