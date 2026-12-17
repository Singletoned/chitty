from dataclasses import replace

from hypothesis import example, given
from hypothesis import strategies as st

from chitty.selection import DependencyFact, TicketFacts, held_up, ranked


def test_hold_excludes_other_and_closed_tickets():
    facts = (
        TicketFacts(
            "TASK-1", "tasks", "blocked", None, None, False, False, labels=("main-check-failed",)
        ),
        TicketFacts("TASK-2", "tasks", "todo", None, None, False, False),
        TicketFacts(
            "TASK-3", "tasks", "done", None, None, False, False, labels=("main-check-failed",)
        ),
    )
    assert (
        ranked(
            facts,
            priorities=(),
            held=held_up(facts),
            priority_of={f.id: f.priority for f in facts},
            order=("todo", "done"),
        )
        == []
    )


@example(
    rows=[
        ("todo", None, None, False, False, False, False, "done"),
        ("todo", None, None, False, False, True, False, "done"),
    ],
    modes=(),
)
@given(
    rows=st.lists(
        st.tuples(
            st.sampled_from(["todo", "doing", "review", "error", "blocked", "done", "dropped"]),
            st.sampled_from([None, "high", "low"]),
            st.sampled_from([None, "human", "agent"]),
            st.booleans(),
            st.booleans(),
            st.booleans(),
            st.booleans(),
            st.sampled_from(["done", "unfinished", "broken"]),
        ),
        min_size=1,
        max_size=8,
    ),
    modes=st.sampled_from([(), ("work",), ("review",), ("errors",)]),
)
def test_main_check_hold_matches_normal_ranking(rows, modes):
    facts = tuple(
        TicketFacts(
            f"TASK-{i + 1}",
            "tasks",
            status,
            priority,
            owner,
            archived,
            locked,
            dependencies=(DependencyFact("TASK-99", dependency),),
            labels=tuple(
                label
                for label, present in (("main-check-failed", labelled), ("bug", bug))
                if present
            ),
        )
        for i, (status, priority, owner, archived, locked, labelled, bug, dependency) in enumerate(
            rows
        )
    )
    plain = tuple(
        replace(f, labels=tuple(x for x in f.labels if x != "main-check-failed")) for f in facts
    )
    kwargs = {
        "priorities": ("high", "low"),
        "held": held_up(facts),
        "priority_of": {f.id: f.priority for f in facts},
        "modes": modes,
    }
    normal_ids = [f.id for f in ranked(plain, **kwargs)]
    open_ids = {
        f.id
        for f in facts
        if not f.archived
        and f.status not in {"done", "dropped"}
        and "main-check-failed" in f.labels
    }
    expected = [i for i in normal_ids if not open_ids or i in open_ids]
    assert [f.id for f in ranked(facts, **kwargs)] == expected
