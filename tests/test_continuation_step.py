from hypothesis import given
from hypothesis import strategies as st

from chitty.run import continuation_step


@given(st.lists(st.booleans(), min_size=1), st.integers(min_value=0, max_value=6))
def test_consecutive_idle_sessions(progress, cap):
    """The runner stops an agent only after more than `cap` idle sessions in a row, and any progress
    resets the count, so stuck agents end but slow ones continue.
    """
    trailing = len(progress) - next(
        (index + 1 for index in range(len(progress) - 1, -1, -1) if progress[index]), 0
    )
    assert continuation_step(progress, cap) == ("stop" if trailing > cap else "continue")
    assert continuation_step([*progress, True], cap) == "continue"
