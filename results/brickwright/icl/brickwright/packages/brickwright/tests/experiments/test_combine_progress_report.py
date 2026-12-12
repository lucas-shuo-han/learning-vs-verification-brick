import json

import pytest

from brickwright.experiments import combine_progress_report as report


def test_report_waits_for_evaluation_before_modifying_file(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "ROOT", tmp_path)
    monkeypatch.setattr(report, "summarize", lambda: {"vqa_done": 36, "vqa_total": 37})
    path = tmp_path / "PROGRESS_SUM.md"
    path.write_text("original")
    with pytest.raises(AssertionError):
        report.write_report()
    assert path.read_text() == "original"


def test_report_preserves_idea_and_entire_experiment_two(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "ROOT", tmp_path)
    monkeypatch.setattr(report, "EVAL", tmp_path / "evaluation")
    thought = "### 实验思路\n\nKEEP THIS IDEA EXACTLY.\n\n"
    second = "## 2. 实验二：Brickwright + Qwen3.5-2B——Agent 能力蒸馏"
    tail = "\n\nKEEP EXPERIMENT TWO, IMAGES AND NUMBERS EXACTLY.\n"
    (tmp_path / "PROGRESS_SUM.md").write_text(
        "INTRO\n\n## 1. 实验一：Brickwright + DeepSeek-v4-flash API——ICL 组合生成\n\n"
        + thought
        + "### 实验结果\nSTALE RESULT\n"
        + second
        + tail,
        encoding="utf-8",
    )
    paired = [f"pair-{i:03d}" for i in range(1, 21) if i not in {4, 7, 12}]
    monkeypatch.setattr(report, "freeze_manifest", lambda: {"paired": paired})
    rows = []
    for i in range(1, 21):
        for c in ["0shot", "2shot"]:
            accepted = c == "2shot" or i not in {4, 7, 12}
            rows.append(
                {
                    "pair_id": f"pair-{i:03d}",
                    "condition": c,
                    "accepted": accepted,
                    "turns": 40 if c == "2shot" else 50 if accepted else 100,
                }
            )
            if accepted:
                path = tmp_path / "evaluation/vqa" / f"pair-{i:03d}" / f"{c}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(
                    json.dumps({"condition": c, "all_requirements_met": True})
                )
    monkeypatch.setattr(report, "receipts", lambda: rows)
    stats = {
        "vqa_done": 37,
        "vqa_total": 37,
        "blind_votes_done": 68,
        "blind_votes_total": 68,
        "conditions": {c: {"gated_vqa_mean": 1.0} for c in ["0shot", "2shot"]},
        "matched_vqa": {c: {"gated_mean": 1.0} for c in ["0shot", "2shot"]},
        "pairwise": {
            rubric: {
                "paired_n": 17,
                "few_shot_vote_share": 0.5,
                "few_shot_wins": 0,
                "zero_shot_wins": 0,
                "order_disagreements": 17,
            }
            for rubric in ["align", "design"]
        },
    }
    monkeypatch.setattr(report, "summarize", lambda: stats)
    report.write_report()
    text = (tmp_path / "PROGRESS_SUM.md").read_text(encoding="utf-8")
    assert thought in text and text.split(second, 1)[1] == tail
    assert "STALE RESULT" not in text and "57.50" in text and "40.00" in text
    assert (tmp_path / "evaluation/progress_report_receipt.json").exists()
