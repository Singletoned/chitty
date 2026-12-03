import os

AGENT_PREFIXES = ("PI_", "CLAUDE_", "CODEX_", "CHITTY_")


def test_no_agent_variables_inherited():
    """No harness or `CHITTY_` variables leak into the test process, so tests never act as the
    developer's real agent session.
    """
    leaked = sorted(k for k in os.environ if k.startswith(AGENT_PREFIXES))
    assert leaked == []
