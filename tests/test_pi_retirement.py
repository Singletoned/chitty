from chitty.store import _add_missing_settings


def test_generated_agent_command_uses_prompt_without_extension_flags():
    """Generated settings suggest `pi -p {prompt}` without the retired Pi extension flags, so new
    setups never depend on that extension.
    """
    generated = _add_missing_settings("", {}, False, "demo", workflow="runner")
    assert 'agent_command = "pi -p {prompt}"' in generated
    assert "--no-extensions" not in generated
    assert "chitty.ts" not in generated
