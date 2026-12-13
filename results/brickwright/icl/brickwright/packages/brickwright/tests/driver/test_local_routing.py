"""Local inference must preserve tools and keep provider credentials separate."""

from types import SimpleNamespace

import pytest

from brickwright.driver.completion import _route, litellm_complete


def test_local_routes_to_loopback_without_deepseek_credentials(monkeypatch):
    monkeypatch.setenv("DS_API", "private-provider-key")
    monkeypatch.delenv("BRICKWRIGHT_LOCAL_API_BASE", raising=False)
    original = {"model": "local/qwen3.5:2b", "messages": [], "timeout": 600}
    routed = _route(original)
    assert routed["model"] == "openai/qwen3.5:2b"
    assert routed["api_base"] == "http://127.0.0.1:11435/v1"
    assert routed["api_key"] == "local"
    assert routed["reasoning_effort"] == "none"
    assert routed["max_tokens"] == 8192
    assert routed["timeout"] == 600
    assert "api_key" not in original


@pytest.mark.parametrize(
    "endpoint", ["https://example.com/v1", "http://localhost.evil/v1"]
)
def test_local_rejects_non_loopback_endpoint(monkeypatch, endpoint):
    monkeypatch.setenv("BRICKWRIGHT_LOCAL_API_BASE", endpoint)
    with pytest.raises(ValueError, match="loopback"):
        _route({"model": "local/qwen3.5:2b"})


def test_local_records_zero_api_cost_and_preserves_tool_calls(monkeypatch):
    import litellm

    response = SimpleNamespace(_hidden_params={}, choices=[object()])
    calls = []

    def completion(**kwargs):
        calls.append(kwargs)
        return response

    monkeypatch.setattr(litellm, "completion", completion)
    monkeypatch.delenv("BRICKWRIGHT_LOCAL_API_BASE", raising=False)
    tools = [{"type": "function", "function": {"name": "validate"}}]
    assert litellm_complete()(model="local/qwen3.5:2b", tools=tools) is response
    assert calls[0]["tools"] == tools
    assert calls[0]["_skip_mcp_handler"] is True
    assert response._hidden_params["response_cost"] == 0.0
