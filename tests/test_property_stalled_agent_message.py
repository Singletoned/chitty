from hypothesis import given
from hypothesis import strategies as st

from chitty.run import stalled_agent_message, stop_reason


@given(
    first_line=st.text().filter(lambda s: s.splitlines() in ([], [s])),
    seconds=st.integers(min_value=0),
    returncode=st.integers(),
    output=st.text(),
)
def test_stalled_agent_message(first_line, seconds, returncode, output):
    """A stalled-agent error gives the exit code, duration and the last 40 output lines, so the
    person can see why the agent stopped without opening the log.
    """
    lines = stalled_agent_message(first_line, seconds, returncode, output).split("\n")
    assert lines[0] == first_line
    assert lines[1] == f"Stopped because: {stop_reason(output) or '(not given)'}"
    assert lines[2] == f"last session: exit {returncode} after {seconds}s"
    assert lines[3:] == (output.splitlines()[-40:] if output else ["(no output)"])
