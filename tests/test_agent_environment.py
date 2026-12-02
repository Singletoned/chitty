import os

AGENT_PREFIXES = ("PI_", "CLAUDE_", "CODEX_", "CHITTY_")


def test_no_agent_variables_inherited():
    leaked = sorted(k for k in os.environ if k.startswith(AGENT_PREFIXES))
    assert leaked == []
