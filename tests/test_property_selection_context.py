from dataclasses import replace

from hypothesis import given
from hypothesis import strategies as st

from chitty.selection import TicketFacts, empty_queue_summary, needs_human, skip_reason


@given(
    status=st.sampled_from(["todo", "doing", "review", "blocked", "done"]),
    owner=st.sampled_from([None, "human", "agent"]),
    archived=st.booleans(),
    locked=st.booleans(),
    context=st.sampled_from(["human", "tasks", "other"]),
)
def test_selection_ignores_context(status, owner, archived, locked, context):
    fact = TicketFacts("TASK-1", context, status, None, owner, archived, locked)
    other = replace(fact, context="human" if context != "human" else "tasks")
    assert skip_reason(fact) == skip_reason(other)
    assert empty_queue_summary([fact]) == empty_queue_summary([other])


def test_unowned_todo_does_not_need_human():
    assert not needs_human("todo", None)
