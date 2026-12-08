from hypothesis import given
from hypothesis import strategies as st

from chitty.selection import TicketFacts, skip_reason


@given(
    st.sampled_from(["todo", "doing"]),
    st.text(min_size=1).filter(lambda value: value != "human"),
    st.booleans(),
)
def test_agent_owner_is_selectable(status, owner, is_agent):
    fact = TicketFacts("TASK-1", "tasks", status, None, owner, False, False)
    agents = frozenset({owner}) if is_agent else frozenset()
    reason = skip_reason(fact, agent_owners=agents)
    assert (reason is None) == is_agent
    if not is_agent:
        assert owner in reason


def test_implicit_untestable_owner_is_still_held():
    fact = TicketFacts("TASK-1", "tasks", "todo", None, None, False, False, labels=("untestable",))
    assert skip_reason(fact, agent_owners=frozenset({"untestable"})) is not None
