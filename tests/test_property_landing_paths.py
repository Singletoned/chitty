from pathlib import PurePosixPath

from hypothesis import given
from hypothesis import strategies as st

from chitty.config import CONTEXT_NAME_RE, RESERVED_CONTEXT_NAMES
from chitty.run import _only_ticket_paths

segment = st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789_-.", max_size=12)
context = st.from_regex(CONTEXT_NAME_RE, fullmatch=True)
path = st.one_of(
    st.lists(segment, max_size=5).map("/".join),
    st.tuples(context, st.lists(segment, min_size=1, max_size=3)).map(
        lambda value: "/".join(["chitty", value[0], *value[1]])
    ),
    st.sampled_from(
        [
            "chitty/human/x.md",
            "chitty/human/archive/x.md",
            "chitty/archive/x.md",
            "chitty/tasks.d/x.md",
            "chitty/human/",
        ]
    ),
)


@given(st.lists(path, max_size=20))
def test_property(paths):
    """`_only_ticket_paths` is true only when every path is a ticket file under a valid context, so
    landing rebases without rerunning checks only when `main` moved by tickets alone.
    """

    def is_ticket(value):
        parts = PurePosixPath(value).parts
        return (
            len(parts) >= 3
            and parts[0] == "chitty"
            and CONTEXT_NAME_RE.fullmatch(parts[1]) is not None
            and parts[1] not in RESERVED_CONTEXT_NAMES
        )

    expected = all(is_ticket(value) for value in paths)
    assert _only_ticket_paths(paths) == expected
    assert _only_ticket_paths(list(reversed(paths))) == expected
