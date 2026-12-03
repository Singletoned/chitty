from hypothesis import given
from hypothesis import strategies as st

from chitty.run import stop_reason


@given(
    st.lists(st.tuples(st.booleans(), st.text(alphabet=st.characters(blacklist_characters="\n\r"))))
)
def test_stop_reason_is_last_marked_line(items):
    lines = [("  Stopped because:" if marked else "ordinary ") + text for marked, text in items]
    marked = [
        line.strip()[len("Stopped because:") :].strip()
        for line in lines
        if line.strip().startswith("Stopped because:")
    ]
    assert stop_reason("\n".join(lines)) == (marked[-1] or None if marked else None)
