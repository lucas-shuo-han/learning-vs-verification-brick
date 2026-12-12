import base64
import contextlib
import json

from brickwright.driver.loop import AgentRuntime
from brickwright.experiments.combine_archive import Archive, audit, dump
from brickwright.experiments.combine_data import pair_specs
from brickwright.experiments.combine_runner import launch_job
from brickwright.experiments.combine_runtime import CombineRuntime, messages_for
from brickwright.tools import ToolOutcome
from brickwright.tools.validation import ValidationReport


def test_frozen_pairs_and_shot_order():
    specs = pair_specs()
    assert len(specs) == 20
    assert len({t for p in specs for t in p["source_ids"]}) == 40
    assert specs[0]["source_ids"] == ["model-002", "model-005"]
    examples = [{"prompt": "A", "code": "code A"}, {"prompt": "B", "code": "code B"}]
    two = messages_for(
        {"role": "system"}, {"role": "user", "content": "target"}, examples, "2shot"
    )
    zero = messages_for(
        {"role": "system"}, {"role": "user", "content": "target"}, examples, "0shot"
    )
    assert [m["role"] for m in two] == [
        "system",
        "user",
        "assistant",
        "user",
        "assistant",
        "user",
    ]
    assert two[-1] == zero[-1]
    assert two[2]["content"] == "```python\ncode A\n```"


def test_two_shot_target_explicitly_requires_using_both_examples():
    from brickwright.experiments.combine_data import task_prompt

    spec = pair_specs()[0]
    zero = task_prompt(spec, "0shot")
    two = task_prompt(spec, "2shot")
    assert spec["target_prompt"] in zero and spec["target_prompt"] in two
    assert "Refer to and use BOTH preceding examples" in two
    assert "model-002" in two and "model-005" in two
    assert "reuse and adapt" in two
    assert "preceding examples" not in zero


def test_request_preserves_exact_image_bytes_and_excludes_key(tmp_path):
    archive = Archive(tmp_path)
    payload = b"first-render-original-bytes"
    url = "data:image/png;base64," + base64.b64encode(payload).decode()
    kwargs = {
        "messages": [
            {
                "role": "user",
                "content": [{"type": "image_url", "image_url": {"url": url}}],
            }
        ],
        "tools": [{"name": "render"}],
        "api_key": "secret",
    }
    folder = archive.request(kwargs, "source1")
    saved = json.loads((folder / "request.json").read_text())
    assert "api_key" not in saved
    assert saved["messages"] == kwargs["messages"]
    assert (tmp_path / archive.assets[0]["path"]).read_bytes() == payload
    archive.image(b"second-render", kind="render", source_sha256="source2")
    assert (tmp_path / archive.assets[0]["path"]).read_bytes() == payload


def test_finalize_demands_current_validation_and_seen_render(
    record, config, monkeypatch, tmp_path
):
    import brickwright.experiments.combine_runtime as module

    runtime = CombineRuntime([], "0shot", Archive(record.path))
    monkeypatch.setattr(module, "render_lock", contextlib.nullcontext)
    image = tmp_path / "image.png"
    image.write_bytes(b"rendered")
    calls = []

    def tool(self, record, config, name, arguments):
        calls.append(name)
        return ToolOutcome(
            "ok", image=image if name == "render" else None, done=name == "finalize"
        )

    monkeypatch.setattr(AgentRuntime, "execute_tool", tool)
    assert not runtime.execute_tool(record, config, "finalize", {}).ok
    assert calls == []
    runtime.validated = record.source_sha256
    rendered = runtime.execute_tool(record, config, "finalize", {})
    assert rendered.image == image and not rendered.done
    assert calls == ["render"]
    # Merely generating a render does not count as submitting it to the model.
    assert runtime.seen is None
    runtime.seen = record.source_sha256
    assert runtime.execute_tool(record, config, "finalize", {}).done
    record.write_build(record.read_build() + "\n# edit\n")
    assert not runtime.execute_tool(record, config, "finalize", {}).ok


def test_independent_model_part_limit_overrides_generated_tests(
    record, config, monkeypatch
):
    runtime = CombineRuntime([], "0shot", Archive(record.path))
    report = ValidationReport(ok=True, brick_count=401)
    monkeypatch.setattr(
        AgentRuntime, "execute_tool", lambda *a: ToolOutcome("ok", report=report)
    )
    outcome = runtime.execute_tool(record, config, "validate", {})
    assert not outcome.ok
    assert "model_parts_1_to_400" in outcome.report.failed_checks
    assert runtime.validated is None


def test_integrity_rejects_missing_tool_result_and_missing_response(tmp_path):
    message = {"role": "assistant", "tool_calls": [{"id": "call1"}]}
    (tmp_path / "messages.jsonl").write_text(json.dumps(message) + "\n")
    dump(tmp_path / "requests/0001/request.json", {})
    result = audit(tmp_path)
    assert not result["complete"] and not result["tool_pairs_complete"]


def test_resume_does_not_repeat_completed_model_failure(tmp_path, monkeypatch):
    import brickwright.experiments.combine_runner as module

    monkeypatch.setattr(module, "OUTPUT", tmp_path)
    dump(tmp_path / "runs/pair-001/0shot/attempt-01/receipt.json", {"accepted": False})
    monkeypatch.setattr(
        module.subprocess,
        "run",
        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("must not rerun")),
    )
    launch_job(("pair-001", "0shot"))


def test_remaining_tasks_run_all_few_shot_before_zero_shot():
    from brickwright.experiments.combine_runner import remaining_job_phases

    phases = remaining_job_phases()
    assert len(phases) == 2
    assert phases[0] == [(f"pair-{i:03d}", "2shot") for i in range(2, 21)]
    assert phases[1] == [(f"pair-{i:03d}", "0shot") for i in range(2, 21)]


def test_retry_policy_excludes_model_outcomes():
    from brickwright.experiments.combine_runner import infrastructure_failure

    assert infrastructure_failure({"stop_reason": "error", "error": "MemoryError"})
    assert infrastructure_failure(
        {"stop_reason": "error", "error": "OSError: [WinError 1450]"}
    )
    assert infrastructure_failure({"stop_reason": "infrastructure_failure"})
    assert not infrastructure_failure(
        {"stop_reason": "max_turns", "error": "MemoryError"}
    )
    assert not infrastructure_failure({"stop_reason": "finalized", "accepted": False})
    assert not infrastructure_failure(
        {"stop_reason": "error", "error": "generated model failed validation"}
    )
