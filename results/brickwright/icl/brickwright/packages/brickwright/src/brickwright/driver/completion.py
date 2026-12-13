"""The litellm completion seam, shared by the builder loop and the critic.

Kept in its own module so the loop and the critique step can each bind (and tests
can each patch) ``litellm_complete`` independently, without an import cycle.
"""

import os
from collections.abc import Callable, Iterable
from typing import Any
from urllib.parse import urlparse


def litellm_complete() -> Callable[..., Any]:
    # Imported lazily so tests can monkeypatch sys.modules["litellm"] before this
    # runs; a module-level import binds the real module too early for that to work.
    import litellm

    # Sanitize tool calls; see https://docs.litellm.ai/docs/completion/message_sanitization
    litellm.modify_params = True

    def complete(**kwargs: Any) -> Any:
        routed: dict[str, Any] = _route(kwargs)
        tools = routed.get("tools")
        if tools and all(tool.get("type") == "function" for tool in tools):
            # LiteLLM 1.106.3 imports optional MCP proxy dependencies even for
            # ordinary function tools. BrickWright executes these tools locally.
            routed = {**routed, "_skip_mcp_handler": True}
        response: Any = litellm.completion(**routed)
        if (kwargs.get("model") or "").startswith("local/"):
            # The local route accepts only loopback servers; no provider API fee.
            response._hidden_params["response_cost"] = 0.0
        if (routed.get("model") or "").startswith("openai/responses/"):
            return _merge_choices(response)
        return response

    return complete


def bad_request_error() -> type[Exception]:
    import litellm

    return litellm.BadRequestError


def _route(kwargs: dict[str, Any]) -> dict[str, Any]:
    """Route DeepSeek credentials, Claude caching, and OpenAI's Responses bridge.

    OpenAI rejects function tools alongside reasoning for gpt-6 on
    ``/v1/chat/completions``, and litellm doesn't list ``reasoning_effort`` among
    gpt-6's params, so it has to be allowed explicitly. The Responses API caches
    prompts automatically, and litellm's injected cache breakpoints defeat that.
    """
    model = kwargs.get("model") or ""
    if model.startswith("local/"):
        api_base = os.environ.get(
            "BRICKWRIGHT_LOCAL_API_BASE", "http://127.0.0.1:11435/v1"
        )
        if urlparse(api_base).hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Local inference requires a loopback API endpoint.")
        routed = {
            **kwargs,
            "model": f"openai/{model.removeprefix('local/')}",
            "api_base": api_base,
            "api_key": "local",
            "reasoning_effort": kwargs.get("reasoning_effort", "none"),
            "allowed_openai_params": ["reasoning_effort"],
            "max_tokens": int(os.environ.get("BRICKWRIGHT_LOCAL_MAX_TOKENS", "8192")),
            "temperature": 0.6,
            "input_cost_per_token": 0.0,
            "output_cost_per_token": 0.0,
        }
        routed.pop("cache_control_injection_points", None)
        return routed
    if model in {
        "deepseek-flash",
        "deepseek/deepseek-flash",
        "openai/deepseek-flash",
        "deepseek-v4-flash",
        "deepseek/deepseek-v4-flash",
        "openai/deepseek-v4-flash",
    }:
        api_key = kwargs.get("api_key") or os.environ.get("DS_API")
        if not api_key:
            raise ValueError(f"Set DS_API before calling {model}.")
        api_base = (
            kwargs.get("api_base")
            or os.environ.get("DS_API_BASE")
            or "https://api.deepseek.com"
        )
        routed = {
            **kwargs,
            "model": f"openai/{model.split('/')[-1]}",
            "api_key": api_key,
            "api_base": api_base,
        }
        if api_base.rstrip("/") in {
            "https://api.deepseek.com",
            "https://api.deepseek.com/v1",
        }:
            # Conservative budget estimate: peak rates, every input token uncached.
            # Verified 2026-11-21: https://api-docs.deepseek.com/quick_start/pricing/
            # Custom prices let LiteLLM price this alias without a cost-map entry.
            routed.setdefault("input_cost_per_token", 0.30 / 1_000_000)
            routed.setdefault("output_cost_per_token", 1.20 / 1_000_000)
        return routed
    if model.removeprefix("anthropic/").startswith("claude-"):
        # Keep the static prefix reusable across builds, and cache the growing
        # conversation through the latest tool result or rendered image.
        return {
            **kwargs,
            "cache_control_injection_points": [
                {"location": "message", "role": "system"},
                {"location": "message", "index": -1},
            ],
        }
    name = model.removeprefix("openai/")
    if not name.startswith("gpt-6"):
        return kwargs
    routed = {**kwargs, "model": f"openai/responses/{name}"}
    routed.pop("cache_control_injection_points", None)
    if "reasoning_effort" in kwargs:
        routed["allowed_openai_params"] = ["reasoning_effort"]
    return routed


def _merge_choices(response: Any) -> Any:
    """Fold the Responses API bridge's choices back into the one callers read.

    The bridge makes each output message (such as a preamble before tool calls) its
    own choice and puts every tool call in a trailing one, so ``choices[0]`` alone
    looks like a final text reply.
    """
    if len(response.choices) < 2:
        return response
    merged = response.choices[0]
    messages = [c.message for c in response.choices]
    # litellm's Message drops unset fields rather than holding None.
    merged.message.content = _join(getattr(m, "content", None) for m in messages)
    merged.message.reasoning_content = _join(
        getattr(m, "reasoning_content", None) for m in messages
    )
    merged.message.tool_calls = [
        tc for m in messages for tc in (getattr(m, "tool_calls", None) or [])
    ] or None
    merged.finish_reason = response.choices[-1].finish_reason
    response.choices = [merged]
    return response


def _join(texts: Iterable[str | None]) -> str | None:
    return "\n\n".join(t for t in texts if t) or None
