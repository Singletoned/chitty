import os

from hypothesis import given
from hypothesis import strategies as st

from chitty.config import PROJECT_NAME_RE
from chitty.ids import ID_RE
from chitty.run import render_command, session_marker


@given(
    words=st.lists(
        st.lists(
            st.one_of(
                st.text().filter(lambda part: "{" not in part),
                st.sampled_from(("{mode}", "{id}", "{prompt}")),
            ),
            min_size=1,
        )
        .map("".join)
        .filter(lambda word: not word.startswith("~")),
        min_size=1,
    ),
    mode=st.sampled_from(("work", "review", "repair")),
    ticket_id=st.one_of(st.from_regex(ID_RE, fullmatch=True), st.just("")),
    project=st.one_of(st.from_regex(PROJECT_NAME_RE, fullmatch=True), st.none()),
    prompt=st.lists(
        st.one_of(
            st.text().filter(lambda part: "{" not in part),
            st.sampled_from(("{mode}", "{id}", "{prompt}")),
        ),
        min_size=1,
    ).map("".join),
)
def test_replaces_placeholders_in_order(words, mode, ticket_id, project, prompt):
    """`{mode}`, `{id}` and `{prompt}` expand in a fixed order, so placeholder text inside the
    prompt stays literal and the agent command is predictable.
    """
    marked_prompt = session_marker(mode, ticket_id or None, project) + "\n\n" + prompt
    expected = tuple(
        word.replace("{mode}", mode).replace("{id}", ticket_id).replace("{prompt}", marked_prompt)
        for word in words
    )
    assert render_command(words, mode, ticket_id, prompt, project) == expected


def test_expands_only_leading_tilde():
    """Only a leading `~` expands to the home directory, so a `~` inside an argument is kept."""
    assert render_command(("~/x", "a~b"), "work", "TASK-1", "", None) == (
        os.path.expanduser("~/x"),
        "a~b",
    )
