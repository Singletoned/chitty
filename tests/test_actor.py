import os
import re
from unittest import mock

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.actor import _COLOURS, _SESSION_IDENTITIES, _readable_name, actor, run_actor
from chitty.errors import ChittyError


def resolve(environment: dict[str, str]) -> str:
    with mock.patch.dict(os.environ, environment, clear=True):
        return actor()


def test_run_actor_uses_run_source():
    """A `chitty run` session gets a stable three-word name distinct from a Pi session with the same
    ID, so runner and agent edits stay apart in history.
    """
    assert run_actor("run-session") == run_actor("run-session")
    assert re.search(r"^[a-z]+-[a-z]+-[a-z]+$", run_actor("run-session"))
    assert run_actor("run-session") != resolve({"PI_SESSION_ID": "run-session"})


@given(
    st.dictionaries(
        st.sampled_from([name for name, _ in _SESSION_IDENTITIES]),
        st.sampled_from(["", "  ", "session", " other "]),
    ),
    st.sampled_from(["", " ", "human", " human ", "agent", " agent "]),
)
def test_identity_precedence(sessions, override):
    """An explicit `CHITTY_ACTOR` beats harness sessions, which beat `human`, and no identity at all
    fails, so every edit names its true author.
    """
    environment = {**sessions, "CHITTY_ACTOR": override}
    explicit = override.strip()
    identities = [(source, sessions.get(name, "").strip()) for name, source in _SESSION_IDENTITIES]
    first = next(((source, value) for source, value in identities if value), None)
    if explicit and explicit != "human":
        expected = explicit
    elif first:
        expected = _readable_name(*first)
    elif explicit:
        expected = "human"
    else:
        with pytest.raises(ChittyError):
            actor(environment)
        return
    assert actor(environment) == expected


def test_override_takes_precedence():
    """`CHITTY_ACTOR` overrides a harness session ID, so a person or script can name the actor
    explicitly.
    """
    assert resolve({"CHITTY_ACTOR": "Ada", "PI_SESSION_ID": "pi-session"}) == "Ada"


def test_harness_session_names_are_stable_and_readable(subtests):
    """Each supported harness's session ID maps to the same readable three-word name every time, so
    one session's edits group under one name.
    """
    for variable in (
        "CLAUDE_CODE_SESSION_ID",
        "PI_SESSION_ID",
        "CODEX_THREAD_ID",
        "CODEX_SESSION_ID",
        "ANTIGRAVITY_CONVERSATION_ID",
    ):
        with subtests.test(variable=variable):
            first = resolve({variable: "session-123"})
            assert first == resolve({variable: "session-123"})
            assert re.search(r"^[a-z]+-[a-z]+-[a-z]+$", first)
            assert first.split("-")[1] in _COLOURS


def test_names_vary_independently_across_sessions():
    """Adjective and colour vary independently across sessions, so concurrent agents rarely share a
    name prefix.
    """
    pairs = set()
    for number in range(500):
        name = resolve({"PI_SESSION_ID": f"session-{number}"})
        adjective, colour, _animal = name.split("-")
        assert colour in _COLOURS
        pairs.add((adjective, colour))
    assert len(pairs) > 100


def test_chitty_pi_session_identity_takes_precedence_over_child_session():
    """`CHITTY_PI_SESSION_ID` wins over a child's `PI_SESSION_ID`, so a Pi subagent acts under its
    parent's name.
    """
    parent = resolve({"PI_SESSION_ID": "parent-session"})
    child = resolve({"CHITTY_PI_SESSION_ID": "parent-session", "PI_SESSION_ID": "child-session"})
    assert child == parent


def test_antigravity_conversation_identity_and_precedence(subtests):
    """An Antigravity conversation ID gives its own name, ranks below Claude Code, and a blank or
    unrelated variable is not an identity.
    """
    antigravity = resolve({"ANTIGRAVITY_CONVERSATION_ID": "conversation-1"})
    codex = resolve({"CODEX_SESSION_ID": "conversation-1"})
    assert antigravity != codex
    assert resolve(
        {
            "CLAUDE_CODE_SESSION_ID": "conversation-1",
            "ANTIGRAVITY_CONVERSATION_ID": "conversation-1",
        }
    ) == resolve({"CLAUDE_CODE_SESSION_ID": "conversation-1"})
    for environment in (
        {"ANTIGRAVITY_AGENT": "agent"},
        {"ANTIGRAVITY_CONVERSATION_ID": "  "},
    ):
        with (
            subtests.test(environment=environment),
            pytest.raises(ChittyError, match="cannot determine actor"),
        ):
            resolve(environment)


def test_missing_identity_fails_loudly():
    """With no identity the error lists every accepted variable, so the user knows how to fix it."""
    with pytest.raises(ChittyError, match="cannot determine actor.*ANTIGRAVITY_CONVERSATION_ID"):
        resolve({})
