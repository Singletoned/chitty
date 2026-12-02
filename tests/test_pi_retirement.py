import unittest

from chitty.store import _add_missing_settings


class TestPiRetirement(unittest.TestCase):
    def test_generated_agent_command_uses_prompt_without_extension_flags(self):
        generated = _add_missing_settings("", {}, False, "demo", workflow="runner")
        assert 'agent_command = "pi -p {prompt}"' in generated
        assert "--no-extensions" not in generated
        assert "chitty.ts" not in generated
