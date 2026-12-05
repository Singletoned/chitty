from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from chitty.commands import code_block
from chitty.run import ERROR_RETRY, _runner_error_note

LANDING_RETRY = (
    "Retry: fix the cause, then `chitty run --errors` retries the landing without an agent."
)


@given(
    phase=st.sampled_from(("setup", "review preparation", "check", "agent", "landing")),
    log_path=st.text(alphabet="abc012 /", min_size=1).map(Path),
)
def test_extra_output_has_blank_line_before_fence(phase: str, log_path: Path):
    """A multi-line runner error puts a blank line before its code fence, so the ticket note
    renders the output as a code block.
    """
    assert (
        _runner_error_note(phase, "first\nsecond", Path("/w"), log_path, None)
        == f"Runner error ({phase}): first\n\nWorktree: `/w`\n\nLog: `{log_path}`\n\n"
        "Error output:\n\n```text\nsecond\n```\n\n"
        + (LANDING_RETRY if phase == "landing" else ERROR_RETRY)
    )


@given(
    phase=st.sampled_from(("setup", "review preparation", "check", "agent", "landing")),
    log_path=st.text(alphabet="abc012 /", min_size=1).map(Path),
    parts=st.lists(
        st.one_of(
            st.text(),
            st.sampled_from(
                ("\n", "\r\n", "\r", "\x85", "\u2028", "```", "Error output:", "Runner error")
            ),
        )
    ),
)
def test_note(phase: str, parts: list[str], log_path: Path):
    """A runner error note puts the first line in the heading and the rest in a fence, whatever
    line endings or Markdown the error holds, so the note stays readable and well formed.
    """
    error = "".join(parts)
    worktree = Path("/work/tree")
    lines = error.splitlines() or [""]
    head = f"Runner error ({phase}): {lines[0]}\n\nWorktree: `{worktree}`\n\nLog: `{log_path}`"
    expected = head
    if any(line.strip() for line in lines[1:]):
        expected += "\n\nError output:\n\n" + code_block("\n".join(lines[1:]))
    assert _runner_error_note(phase, error, worktree, log_path, None) == expected + "\n\n" + (
        LANDING_RETRY if phase == "landing" else ERROR_RETRY
    )
