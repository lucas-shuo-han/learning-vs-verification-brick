import hashlib
import json

import pytest

from brickwright.experiments import combine_dashboard as dashboard


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def test_active_source_edits_invalidate_previous_validation(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard, "OUTPUT", tmp_path)
    monkeypatch.setattr(dashboard, "process_alive", lambda pid: True)
    attempt = tmp_path / "runs/pair-001/2shot/attempt-01"
    record = attempt / "records/test"
    put(attempt / "running.json", {"pid": 123, "started": 1})
    (attempt.parent / "attempt-01.log").write_text("worker log")
    put(record / "meta.json", {"generation": {"config": {"max_turns": 100}}})
    (record / "build.py").write_text("old code")
    old_sha = hashlib.sha256(b"old code").hexdigest()
    put(
        record / "snapshots/001/report.json",
        {"ok": True, "brick_count": 12, "source_sha256": old_sha},
    )
    first = dashboard.run_state("pair-001", "2shot")
    assert first["validation"] == "passed"
    (record / "build.py").write_text("changed code")
    put(record / "requests/0001/response.json", {})
    second = dashboard.run_state("pair-001", "2shot")
    assert second["validation"] == "stale"
    assert second["responses"] == 1  # Reads changes without restarting.
    assert second["final_image"] is None


def test_failed_run_never_labels_leftover_image_as_final(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard, "OUTPUT", tmp_path)
    attempt = tmp_path / "runs/pair-001/2shot/attempt-01"
    record = attempt / "records/test"
    put(record / "meta.json", {})
    (record / "build.py").write_text("code")
    (record / "out").mkdir()
    (record / "out/build.png").write_bytes(b"old render")
    put(attempt / "receipt.json", {"accepted": False, "finalized": False, "turns": 100})
    result = dashboard.run_state("pair-001", "2shot")
    assert result["status"] == "failed"
    assert result["turns"] == 100
    assert result["final_image"] is None


def test_file_serving_cannot_escape_experiment_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard, "OUTPUT", tmp_path / "experiment")
    (tmp_path / "experiment").mkdir()
    (tmp_path / "private.txt").write_text("not an experiment artifact")
    with pytest.raises(FileNotFoundError):
        dashboard.safe_file("../private.txt")


def test_new_retry_is_displayed_instead_of_old_completed_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard, "OUTPUT", tmp_path)
    monkeypatch.setattr(dashboard, "process_alive", lambda pid: True)
    base = tmp_path / "runs/pair-001/2shot"
    put(
        base / "attempt-01/receipt.json",
        {"accepted": False, "stop_reason": "infrastructure_failure"},
    )
    attempt = base / "attempt-02"
    record = attempt / "records/retry"
    put(attempt / "running.json", {"pid": 123})
    put(record / "meta.json", {})
    (record / "build.py").write_text("new source")
    result = dashboard.run_state("pair-001", "2shot")
    assert result["status"] == "running"
    assert result["attempts"] == 2
    assert result["history"][0]["stop_reason"] == "infrastructure_failure"
