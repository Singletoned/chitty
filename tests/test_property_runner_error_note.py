import unittest
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from chitty.commands import code_block
from chitty.run import ERROR_RETRY, _runner_error_note


class TestRunnerErrorNoteProperties(unittest.TestCase):
    def test_extra_output_has_blank_line_before_fence(self):
        self.assertEqual(
            _runner_error_note("check", "first\nsecond", Path("/w")),
            "Runner error (check): first\n\nWorktree: `/w`\n\n"
            "Error output:\n\n```text\nsecond\n```\n\n"
            "Retry: fix the cause, then `chitty run --errors` starts a repair agent, "
            "which returns it to `review` or sets it to `blocked` with the reason.",
        )

    @given(
        phase=st.sampled_from(("setup", "review preparation", "check", "agent", "landing")),
        parts=st.lists(
            st.one_of(
                st.text(),
                st.sampled_from(
                    ("\n", "\r\n", "\r", "\x85", "\u2028", "```", "Error output:", "Runner error")
                ),
            )
        ),
    )
    def test_note(self, phase: str, parts: list[str]):
        error = "".join(parts)
        worktree = Path("/work/tree")
        lines = error.splitlines() or [""]
        head = f"Runner error ({phase}): {lines[0]}\n\nWorktree: `{worktree}`"
        expected = head
        if any(line.strip() for line in lines[1:]):
            expected += "\n\nError output:\n\n" + code_block("\n".join(lines[1:]))
        self.assertEqual(
            _runner_error_note(phase, error, worktree), expected + "\n\n" + ERROR_RETRY
        )
