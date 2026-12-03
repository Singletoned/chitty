import signal

from hypothesis import example, given
from hypothesis import strategies as st

from chitty.run import agent_exit, loop_step, status_outcome


@given(returncode=st.integers(), timed_out=st.booleans())
@example(returncode=0, timed_out=False)
@example(returncode=3, timed_out=False)
@example(returncode=-signal.SIGINT, timed_out=False)
@example(returncode=-signal.SIGINT, timed_out=True)
def test_agent_exit(returncode: int, timed_out: bool):
    """A timeout outranks an interrupt, which outranks a failure, so the runner reports and handles
    each agent exit by its real cause.
    """
    expected = (
        "timed out"
        if timed_out
        else ("interrupted" if returncode == -signal.SIGINT else "failed" if returncode else "ok")
    )
    assert agent_exit(returncode, timed_out) == expected


@given(old=st.text(), new=st.text())
@example(old="doing", new="done")
def test_status_outcome(old: str, new: str):
    """Only a move to `done` means land and any other change means changed, so the runner never
    lands a ticket that did not finish.
    """
    expected = "unchanged" if old == new else "land" if new == "done" else "changed"
    assert status_outcome(old, new) == expected


@given(returncode=st.integers())
@example(returncode=0)
@example(returncode=3)
@example(returncode=-signal.SIGINT)
def test_loop_step(returncode: int):
    """`chitty run --loop` keeps going on success or no next ticket and otherwise stops with a
    shell-style exit code, so a signal shows as `128 + n`.
    """
    expected = (
        (True, 0)
        if returncode in (0, 3)
        else (False, returncode if returncode > 0 else 128 - returncode)
    )
    assert loop_step(returncode) == expected
