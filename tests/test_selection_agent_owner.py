from hypothesis import given
from hypothesis import strategies as st

from chitty.selection import TicketFacts, needs_human, skip_reason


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


@given(
    st.sampled_from(["todo", "doing", "review"]),
    st.text(min_size=1).filter(lambda value: value != "human"),
    st.sets(st.text(min_size=1)).map(frozenset),
    st.sampled_from(["human", "agent", "other"]),
)
def test_held_owner_reason(status, name, agents, kind):
    if kind == "human":
        owner = "human"
    else:
        owner = name
        agents = agents | {owner} if kind == "agent" else agents - {owner}
    fact = TicketFacts("TASK-1", "tasks", status, None, owner, False, False)
    reason = skip_reason(fact, agent_owners=agents)
    if owner == "human":
        expected = "👤 human"
    elif owner not in agents:
        expected = f"🔒 held by {owner}: not in agent_commands"
    elif status == "review":
        expected = f"🔒 held by {owner}"
    else:
        expected = None
    assert reason == expected
    assert (reason is not None and reason.startswith("👤")) == needs_human(status, owner)


def test_untestable_label_does_not_hold_ticket():
    fact = TicketFacts("TASK-1", "tasks", "todo", None, None, False, False, labels=("untestable",))
    assert skip_reason(fact, agent_owners=frozenset({"untestable"})) is None
