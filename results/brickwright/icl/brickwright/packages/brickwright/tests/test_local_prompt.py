"""The compact prompt keeps physical checks and teaches the installed API."""

import importlib.util
from pathlib import Path
from typing import Any

import bricklayer as bl
import pytest

_SOURCE = Path(__file__).resolve().parents[3] / "scripts/generate_local_compact.py"
_SPEC = importlib.util.spec_from_file_location("local_compact", _SOURCE)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)


def test_compact_prompt_retains_all_required_physical_checks():
    prompt = _MODULE.compact_prompt()
    assert len(prompt) < 15000
    for name in ("check_no_floating", "check_no_collisions", "check_connected"):
        assert name in prompt
    assert "stack(" in prompt and "offset" in prompt


@pytest.mark.parametrize("mode", ["guided", "minimal"])
def test_example_builds_a_valid_connected_platform_and_block(mode):
    if mode == "guided":
        prompt = _MODULE.compact_prompt(guided=True)
    else:
        spec = importlib.util.spec_from_file_location(
            "local_minimal", _SOURCE.with_name("generate_local_minimal.py")
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        prompt = module.PROMPT
        assert len(prompt) < 3000
    sample = prompt.rsplit("```python\n", 1)[1]
    source = sample.split("```", 1)[0]
    namespace: dict[str, Any] = {"bl": bl}
    exec(source, namespace)
    build = namespace["create_build"]()
    assert build.brick_count == 2
    assert build.is_valid() and build.is_connected()
