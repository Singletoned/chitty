from hypothesis import given
from hypothesis import strategies as st

import chitty
from chitty.config import PROJECT_NAME_RE
from chitty.ids import ID_RE
from chitty.run import session_marker


@given(
    role=st.sampled_from(("work", "review", "repair", "rebase", "cold-read", "triage")),
    ticket_id=st.one_of(st.from_regex(ID_RE, fullmatch=True), st.none()),
    project=st.one_of(st.from_regex(PROJECT_NAME_RE, fullmatch=True), st.none()),
)
def test_marker_holds_given_fields(role, ticket_id, project):
    marker = session_marker(role, ticket_id, project)
    assert marker.startswith("chitty-session: ")
    assert "\n" not in marker
    fields = [part.split("=", 1) for part in marker.removeprefix("chitty-session: ").split(" ")]
    expected = [("role", role)]
    if ticket_id is not None:
        expected.append(("ticket", ticket_id))
    if project is not None:
        expected.append(("project", project))
    expected.append(("version", chitty.__version__))
    assert fields == [list(field) for field in expected]
