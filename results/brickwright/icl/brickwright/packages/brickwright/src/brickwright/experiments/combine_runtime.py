"""Original BrickWright tools with experiment acceptance and archival hooks."""

import contextlib
import time

from brickwright.config import Config
from brickwright.driver.loop import AgentRuntime
from brickwright.driver.messages import user_message
from brickwright.tools import ToolOutcome
from brickwright.tools.registry import validation_outcome
from brickwright.tools.testing import CheckResult
from brickwright.tools.validation import save_validation

from .combine_archive import Archive
from .combine_data import OUTPUT


@contextlib.contextmanager
def render_lock():
    """Serialize WGPU work across independent worker processes on Windows."""
    import msvcrt

    file = OUTPUT / "render.lock"
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a+b") as f:
        if file.stat().st_size == 0:
            f.write(b"0")
            f.flush()
        while True:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(0.25)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def messages_for(system: dict, target: dict, examples: list[dict], condition: str):
    messages = [system]
    if condition == "2shot":
        for example in examples:
            messages.extend(
                [
                    {"role": "user", "content": example["prompt"]},
                    {
                        "role": "assistant",
                        "content": "```python\n" + example["code"] + "\n```",
                    },
                ]
            )
    messages.append(target)
    return messages


class CombineRuntime(AgentRuntime):
    def __init__(self, examples: list[dict], condition: str, archive: Archive):
        self.examples = examples
        self.condition = condition
        self.archive = archive
        self.validated = None
        self.rendered = None
        self.seen = None
        self.pending_call_ids: list[str] = []

    def system_message(self, config: Config):
        message = super().system_message(config)
        message["content"] += """\n\n## Model ICL-combine experiment
The two earlier prompt/code pairs, when present, are reference examples only.
Build the NEW target, combining its entities and spatial relationships rather
than placing unchanged source models side by side. Use at most 400 parts.
Call validate, then render and inspect the returned image before finalize.
After editing source, validate and render the new source again. If separate
assemblies are explicitly required, test their justified expected component count.
Do not weaken physical checks or remove target features to pass validation.
"""
        return message

    def initial_messages(self, record, config):
        return messages_for(
            self.system_message(config),
            user_message(record),
            self.examples,
            self.condition,
        )

    def execute_tool(self, record, config, name, arguments):
        if name == "finalize":
            if self.validated != record.source_sha256:
                outcome = ToolOutcome(
                    "Finalize blocked: call validate successfully on the current source (at most 400 parts).",
                    ok=False,
                )
            elif (
                self.rendered != record.source_sha256
                or self.seen != record.source_sha256
            ):
                # Return the actual image instead of permitting a visually unexamined export.
                with render_lock():
                    outcome = super().execute_tool(record, config, "render", {})
                if outcome.ok and outcome.image is not None:
                    self.rendered = record.source_sha256
                    outcome.content += " Inspect this image, then call finalize again without changing the source; edits require validation and rendering again."
            else:
                with render_lock():
                    outcome = super().execute_tool(record, config, name, arguments)
        elif name == "render":
            with render_lock():
                outcome = super().execute_tool(record, config, name, arguments)
            if outcome.ok and outcome.image is not None:
                self.rendered = record.source_sha256
        else:
            outcome = super().execute_tool(record, config, name, arguments)
        if outcome.report is not None and name == "validate":
            report = outcome.report
            passed = report.brick_count is not None and 0 < report.brick_count <= 400
            check = CheckResult(
                name="model_parts_1_to_400",
                passed=passed,
                detail=None if passed else f"Actual count: {report.brick_count}",
            )
            report = report.model_copy(
                update={"ok": report.ok and passed, "checks": [*report.checks, check]}
            )
            report = save_validation(record, record.read_build(), report)
            self.validated = record.source_sha256 if report.ok else None
            outcome = validation_outcome(report)
        if outcome.done and outcome.report is not None:
            count = outcome.report.brick_count
            if count is None or not 0 < count <= 400:
                record.clear_exports()
                record.update_meta(finalized=False)
                outcome = ToolOutcome(
                    "Finalization rejected: actual final build exceeds the Model part limit or has unknown count.",
                    ok=False,
                    report=outcome.report.model_copy(update={"ok": False}),
                )
        self.archive.tool(record, name, arguments, outcome)
        self.archive.event(
            "tool_call_binding",
            tool_call_id=self.pending_call_ids.pop(0)
            if self.pending_call_ids
            else None,
            tool=name,
            source_sha256=record.source_sha256,
        )
        return outcome
