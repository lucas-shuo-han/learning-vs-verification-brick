"""DeepSeek routing tests, runnable with stdlib unittest before dependency setup."""

import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch

_SOURCE = Path(__file__).resolve().parents[2] / "src/brickwright/driver/completion.py"
_SPEC = importlib.util.spec_from_file_location("completion_under_test", _SOURCE)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)


class DeepSeekRoutingTests(unittest.TestCase):
    def test_routes_flash_aliases_using_ds_api_without_changing_input(self):
        with patch.dict(os.environ, {"DS_API": "test-key"}, clear=True):
            for model in (
                "deepseek-flash",
                "deepseek/deepseek-flash",
                "openai/deepseek-flash",
                "deepseek-v4-flash",
                "deepseek/deepseek-v4-flash",
                "openai/deepseek-v4-flash",
            ):
                with self.subTest(model=model):
                    original = {"model": model, "messages": [], "timeout": 60}
                    routed = _MODULE._route(original)
                    self.assertEqual(routed["model"], f"openai/{model.split('/')[-1]}")
                    self.assertEqual(routed["api_key"], "test-key")
                    self.assertEqual(routed["api_base"], "https://api.deepseek.com")
                    self.assertEqual(routed["timeout"], 60)
                    self.assertNotIn("api_key", original)

    def test_accepts_custom_base_url(self):
        with patch.dict(
            os.environ,
            {"DS_API": "test-key", "DS_API_BASE": "https://example.test/v1"},
            clear=True,
        ):
            self.assertEqual(
                _MODULE._route({"model": "deepseek-flash"})["api_base"],
                "https://example.test/v1",
            )

    def test_explicit_connection_options_take_precedence(self):
        with patch.dict(os.environ, {}, clear=True):
            routed = _MODULE._route(
                {
                    "model": "deepseek-flash",
                    "api_key": "explicit-key",
                    "api_base": "https://example.test/v1",
                }
            )
            self.assertEqual(routed["api_key"], "explicit-key")
            self.assertEqual(routed["api_base"], "https://example.test/v1")

    def test_missing_key_reports_environment_variable(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            self.assertRaisesRegex(ValueError, "DS_API"),
        ):
            _MODULE._route({"model": "deepseek-flash"})

    def test_other_providers_still_pass_through(self):
        with patch.dict(os.environ, {"DS_API": "test-key"}, clear=True):
            kwargs = {"model": "openai/gpt-5.5", "messages": []}
            self.assertEqual(_MODULE._route(kwargs), kwargs)


if __name__ == "__main__":
    unittest.main()
