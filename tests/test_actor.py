import os
import unittest
from unittest import mock

from hypothesis import given
from hypothesis import strategies as st

from chitty.actor import _SESSION_IDENTITIES, _readable_name, actor
from chitty.errors import ChittyError


class TestActor(unittest.TestCase):
    def resolve(self, environment: dict[str, str]) -> str:
        from chitty.actor import actor

        with mock.patch.dict(os.environ, environment, clear=True):
            return actor()

    def test_run_actor_uses_run_source(self):
        from chitty.actor import run_actor

        self.assertEqual(run_actor("run-session"), run_actor("run-session"))
        self.assertRegex(run_actor("run-session"), r"^[a-z]+-[a-z]+-[a-z]+$")
        self.assertNotEqual(
            run_actor("run-session"), self.resolve({"PI_SESSION_ID": "run-session"})
        )

    @given(
        st.dictionaries(
            st.sampled_from([name for name, _ in _SESSION_IDENTITIES]),
            st.sampled_from(["", "  ", "session", " other "]),
        ),
        st.sampled_from(["", " ", "human", " human ", "agent", " agent "]),
    )
    def test_identity_precedence(self, sessions, override):
        environment = {**sessions, "CHITTY_ACTOR": override}
        explicit = override.strip()
        identities = [
            (source, sessions.get(name, "").strip()) for name, source in _SESSION_IDENTITIES
        ]
        first = next(((source, value) for source, value in identities if value), None)
        if explicit and explicit != "human":
            expected = explicit
        elif first:
            expected = _readable_name(*first)
        elif explicit:
            expected = "human"
        else:
            with self.assertRaises(ChittyError):
                actor(environment)
            return
        self.assertEqual(actor(environment), expected)

    def test_override_takes_precedence(self):
        self.assertEqual(
            self.resolve({"CHITTY_ACTOR": "Ada", "PI_SESSION_ID": "pi-session"}), "Ada"
        )

    def test_harness_session_names_are_stable_and_readable(self):
        for variable in (
            "CLAUDE_CODE_SESSION_ID",
            "PI_SESSION_ID",
            "CODEX_THREAD_ID",
            "CODEX_SESSION_ID",
            "ANTIGRAVITY_CONVERSATION_ID",
        ):
            with self.subTest(variable=variable):
                first = self.resolve({variable: "session-123"})
                self.assertEqual(first, self.resolve({variable: "session-123"}))
                self.assertRegex(first, r"^[a-z]+-[a-z]+-[a-z]+$")
                from chitty.actor import _COLOURS

                self.assertIn(first.split("-")[1], _COLOURS)

    def test_names_vary_independently_across_sessions(self):
        from chitty.actor import _COLOURS

        pairs = set()
        for number in range(500):
            name = self.resolve({"PI_SESSION_ID": f"session-{number}"})
            adjective, colour, _animal = name.split("-")
            self.assertIn(colour, _COLOURS)
            pairs.add((adjective, colour))
        self.assertGreater(len(pairs), 100)

    def test_chitty_pi_session_identity_takes_precedence_over_child_session(self):
        parent = self.resolve({"PI_SESSION_ID": "parent-session"})
        child = self.resolve(
            {"CHITTY_PI_SESSION_ID": "parent-session", "PI_SESSION_ID": "child-session"}
        )
        self.assertEqual(child, parent)

    def test_antigravity_conversation_identity_and_precedence(self):
        antigravity = self.resolve({"ANTIGRAVITY_CONVERSATION_ID": "conversation-1"})
        codex = self.resolve({"CODEX_SESSION_ID": "conversation-1"})
        self.assertNotEqual(antigravity, codex)
        self.assertEqual(
            self.resolve(
                {
                    "CLAUDE_CODE_SESSION_ID": "conversation-1",
                    "ANTIGRAVITY_CONVERSATION_ID": "conversation-1",
                }
            ),
            self.resolve({"CLAUDE_CODE_SESSION_ID": "conversation-1"}),
        )
        for environment in (
            {"ANTIGRAVITY_AGENT": "agent"},
            {"ANTIGRAVITY_CONVERSATION_ID": "  "},
        ):
            with (
                self.subTest(environment=environment),
                self.assertRaisesRegex(ChittyError, "cannot determine actor"),
            ):
                self.resolve(environment)

    def test_missing_identity_fails_loudly(self):
        with self.assertRaisesRegex(
            ChittyError, "cannot determine actor.*ANTIGRAVITY_CONVERSATION_ID"
        ):
            self.resolve({})
