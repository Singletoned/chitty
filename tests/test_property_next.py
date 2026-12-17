"""Properties of pure next-ticket selection."""

import random
from collections import Counter
from dataclasses import replace

from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty.ids import TaskId
from chitty.selection import (
    MAX_EMPTY_QUEUE_BLOCKERS,
    DependencyFact,
    TicketFacts,
    dependency_marker,
    empty_queue_summary,
    eventual_queue,
    held_up,
    ranked,
    skip_reason,
)
from chitty.selection import STATUSES as PICK_ORDER
from chitty.selection import (
    choose as select,
)
from tests import examples

STATUSES = (
    "review",
    "doing",
    "todo",
    "done",
    "backlog",
    "blocked",
    "planning",
    "cold-read",
    "error",
    "to-approve",
)
PRIORITIES = ("high", "medium", None, "low")
TEST_STATUS_RANK = {status: i for i, status in enumerate(("review", "doing", "todo"))}
CONFIG_PRIORITIES = ("high", "medium", "", "low")
TEST_PRIORITY_RANK = {"high": 0, "medium": 1, None: 2, "low": 3}


LABELS = ((), ("bug",), ("cli",), ("cli", "bug"), ("bugs",), ("untestable",), ("untestable", "bug"))


def model_owner(fact):
    return fact.owner


@st.composite
def facts_strategy(draw):
    dependency = st.lists(
        st.builds(
            DependencyFact,
            reference=st.just("TASK-900"),
            state=st.sampled_from(("done", "unfinished", "broken")),
            error=st.just("failure"),
            status=st.sampled_from((None, "todo", "doing", "review", "dropped")),
        ),
        max_size=2,
    ).map(tuple)
    fact = st.builds(
        TicketFacts,
        id=st.integers(min_value=1, max_value=999).map(lambda n: f"TASK-{n}"),
        context=st.sampled_from(("work", "human", "other")),
        status=st.sampled_from(STATUSES),
        priority=st.sampled_from(PRIORITIES),
        owner=st.sampled_from((None, "agent", "human", "untestable")),
        archived=st.booleans(),
        locked=st.booleans(),
        dependencies=dependency,
        labels=st.sampled_from(LABELS),
    )
    # Most samples contain several eligible tickets, making ordering meaningful.
    preferred = st.builds(
        TicketFacts,
        id=st.integers(min_value=1, max_value=999).map(lambda n: f"TASK-{n}"),
        context=st.just("work"),
        status=st.sampled_from(("review", "doing", "todo")),
        priority=st.sampled_from(PRIORITIES),
        owner=st.none(),
        archived=st.just(False),
        locked=st.just(False),
        dependencies=st.just(()),
        labels=st.sampled_from(LABELS),
    )
    count = draw(st.integers(min_value=2, max_value=5))
    return draw(st.lists(preferred, min_size=count, max_size=count) | st.lists(fact, max_size=20))


@st.composite
def eventual_facts(draw):
    facts = list({f.id: f for f in draw(facts_strategy())}.values())
    result = []
    for fact in facts:
        targets = draw(st.lists(st.sampled_from(facts), max_size=3))
        dependencies = tuple(
            DependencyFact(
                target.id.lower() if draw(st.booleans()) else target.id,
                "done" if target.status == "done" or target.archived else "unfinished",
            )
            for target in targets
        )
        result.append(
            replace(
                fact, dependencies=dependencies, conflict=draw(st.sampled_from((None, "conflict")))
            )
        )
    return tuple(result)


@settings(max_examples=examples(300))
@given(
    eventual_facts(),
    st.permutations(PICK_ORDER),
    st.sets(st.sampled_from(("untestable", "alice"))).map(frozenset),
)
def test_eventual_queue_properties(facts, order, agent_owners):
    unlocked = tuple(replace(f, locked=False) for f in facts)

    def candidates(current):
        return ranked(
            current,
            order=order,
            priorities=CONFIG_PRIORITIES,
            agent_owners=agent_owners,
            held=held_up(current),
            priority_of={f.id: f.priority for f in current},
        )

    result = eventual_queue(
        facts, order=order, priorities=CONFIG_PRIORITIES, agent_owners=agent_owners
    )
    initial = candidates(unlocked)
    assert (result[0].id if result else None) == (initial[0].id if initial else None)
    ids = [f.id for f in result]
    assert len(ids) == len(set(ids))
    original = {f.id: f for f in facts}
    for i, fact in enumerate(result):
        if fact.status == "todo":
            assert all(
                d.state == "done" or str(TaskId.parse(d.reference)) in ids[:i]
                for d in original[fact.id].dependencies
            )
    completed = set(ids)
    final = tuple(
        replace(
            f,
            status="done" if f.id in completed else f.status,
            dependencies=tuple(
                replace(d, state="done") if str(TaskId.parse(d.reference)) in completed else d
                for d in f.dependencies
            ),
        )
        for f in unlocked
    )
    assert not candidates(final)


def independently_choosable(fact, mode=None, owner=None):
    allowed = {"review", "doing", "todo"}
    if mode == "work":
        allowed = {"doing", "todo"}
    elif mode == "review":
        allowed = {"review"}
    return (
        not fact.archived
        and not fact.locked
        and fact.owner != "human"
        and fact.status in allowed
        and (model_owner(fact) == owner if owner is not None else model_owner(fact) is None)
        and not any(d.state != "done" for d in fact.dependencies)
    )


def choose(facts, **kwargs):
    return select(
        facts,
        held={f.id: frozenset() for f in facts},
        priority_of={f.id: f.priority for f in facts},
        **kwargs,
    )


@settings(max_examples=examples(300))
@example(
    [
        TicketFacts("TASK-900", "work", "todo", "low", None, False, False),
        TicketFacts("TASK-1", "work", "todo", "medium", None, False, False),
        TicketFacts(
            "TASK-2",
            "work",
            "todo",
            "high",
            None,
            False,
            False,
            (DependencyFact("TASK-900", "unfinished"),),
        ),
    ],
    (),
    None,
    PICK_ORDER,
)
@given(
    facts_strategy(),
    st.sampled_from(((), ("work",), ("review",), ("errors",))),
    st.sampled_from((None, "agent", "untestable")),
    st.permutations(PICK_ORDER),
)
def test_ranked_matches_choose(facts, modes, owner, order):
    # Real repositories have unique IDs; the strategy can generate duplicates.
    facts = tuple({fact.id: fact for fact in facts}.values())
    kwargs = {
        "priorities": CONFIG_PRIORITIES,
        "held": held_up(facts),
        "priority_of": {fact.id: fact.priority for fact in facts},
        "modes": modes,
        "owner": owner,
        "order": order,
    }
    queue = ranked(facts, **kwargs)
    eligible = [fact for fact in facts if select((fact,), **kwargs) == fact]
    assert len(queue) == len(eligible)
    assert set(queue) == set(eligible)

    def key(fact):
        priorities = [fact.priority] + [kwargs["priority_of"][id] for id in kwargs["held"][fact.id]]
        return (
            order.index(fact.status),
            "bug" not in fact.labels,
            min(TEST_PRIORITY_RANK[priority] for priority in priorities),
            -len(kwargs["held"][fact.id]),
            TaskId.parse(fact.id),
        )

    assert queue == sorted(eligible, key=key)
    assert (queue[0] if queue else None) == select(facts, **kwargs)


@settings(max_examples=examples(300))
@example(
    [
        TicketFacts(f"TASK-{i}", "work", "todo", None, "human" if i % 2 else "agent", False, False)
        for i in range(1, 2 * (MAX_EMPTY_QUEUE_BLOCKERS + 2) + 1)
    ],
    [],
    [],
    0,
    (),
    None,
    PICK_ORDER,
)
@example(
    [TicketFacts("TASK-1", "work", "review", None, "untestable", False, False)],
    [],
    [],
    0,
    (),
    None,
    PICK_ORDER,
)
@example(
    [TicketFacts("TASK-1", "work", "doing", None, None, False, False)],
    [[(1, False)]],
    [],
    0,
    (),
    None,
    PICK_ORDER,
)
@given(
    facts_strategy(),
    st.lists(st.lists(st.tuples(st.integers(1, 8), st.booleans()), max_size=10), max_size=20),
    st.lists(st.booleans(), max_size=20),
    st.integers(),
    st.sampled_from(((), ("work",), ("review",), ("errors",))),
    st.sampled_from((None, "agent", "untestable")),
    st.sampled_from((PICK_ORDER, ("todo",), ("error",), ("todo", "error"))),
)
def test_empty_queue_summary_properties(facts, dependencies, conflicts, data, modes, owner, order):
    """When nothing can be chosen, the summary counts every ticket in scope by skip reason and names
    the top blockers, whatever the input order.
    """
    facts = list({fact.id: fact for fact in facts}.values())
    references = [f.id for f in facts] + ["TASK-9000"]
    facts = [
        replace(
            f,
            dependencies=tuple(
                DependencyFact(
                    references[n % len(references)].lower()
                    if lower
                    else references[n % len(references)],
                    "unfinished",
                    status="blocked",
                )
                for n, lower in (dependencies[i] if i < len(dependencies) else [])
            )
            + tuple(d for d in f.dependencies if d.state == "broken"),
            conflict="conflict" if i < len(conflicts) and conflicts[i] else None,
        )
        for i, f in enumerate(facts)
    ]
    if choose(tuple(facts), priorities=CONFIG_PRIORITIES, modes=modes, owner=owner, order=order):
        return
    allowed = {"work": {"doing", "todo"}, "review": {"review"}, "errors": {"error"}}
    scope = [
        f
        for f in facts
        if not f.archived and f.status in order and (not modes or f.status in allowed[modes[0]])
    ]
    counts = Counter()
    counts["to approve"] = sum(not f.archived and f.status == "to-approve" for f in facts)
    blockers = Counter()
    named = {"human": [], "owned": []}
    by_id = {TaskId.parse(f.id): f for f in facts}
    blocker_status = {}

    def ends(task_id, status, path):
        fact = by_id.get(task_id)
        if fact is not None:
            status = fact.status
        dependencies = (
            [] if fact is None else [d for d in fact.dependencies if d.state == "unfinished"]
        )
        if task_id in path or not dependencies:
            blocker_status[task_id] = status
            return {task_id}
        result = set()
        for dependency in dependencies:
            result |= ends(TaskId.parse(dependency.reference), dependency.status, path | {task_id})
        return result

    for f in scope:
        if f.conflict is not None:
            reason = "conflict"
        elif f.status in TEST_STATUS_RANK and f.locked:
            reason = "running"
        elif f.status in TEST_STATUS_RANK and f.owner == "human":
            reason = "human"
        elif f.status in TEST_STATUS_RANK and owner is None and model_owner(f) is not None:
            reason = "owned"
        elif owner is not None and model_owner(f) != owner:
            reason = f"not owned by {owner}"
        elif f.status in TEST_STATUS_RANK and any(d.state == "broken" for d in f.dependencies):
            reason = "broken dependency"
        else:
            reason = "waiting"
            assert f.status in TEST_STATUS_RANK
            chain_ends = set()
            for d in f.dependencies:
                if d.state == "unfinished":
                    chain_ends |= ends(TaskId.parse(d.reference), d.status, {TaskId.parse(f.id)})
            blockers.update(chain_ends)
        counts[reason] += 1
        if reason in named:
            named[reason].append(f)
    assert sum(counts.values()) == len(scope) + counts["to approve"]
    lines = []
    if counts["waiting"]:
        ranked = sorted(blockers, key=lambda b: (-blockers[b], b))
        text = ", ".join(
            f"{b}{f' ({blocker_status[b]})' if blocker_status[b] is not None else ''} "
            f"blocks {blockers[b]}"
            for b in ranked[:MAX_EMPTY_QUEUE_BLOCKERS]
        )
        if len(ranked) > MAX_EMPTY_QUEUE_BLOCKERS:
            text += f", and {len(ranked) - MAX_EMPTY_QUEUE_BLOCKERS} more"
        lines.append(f"{counts['waiting']} waiting: {text}")
    for reason in ("human", "owned"):
        tickets = sorted(named[reason], key=lambda f: TaskId.parse(f.id))
        if tickets:
            text = ", ".join(
                f"{f.id} ({f.owner})" if reason == "owned" else f.id
                for f in tickets[:MAX_EMPTY_QUEUE_BLOCKERS]
            )
            if len(tickets) > MAX_EMPTY_QUEUE_BLOCKERS:
                text += f", and {len(tickets) - MAX_EMPTY_QUEUE_BLOCKERS} more"
            lines.append(f"{len(tickets)} {reason}: {text}")
    labels = (
        "to approve",
        "running",
        f"not owned by {owner}",
        "broken dependency",
        "conflict",
    )
    other = [f"{counts[label]} {label}" for label in labels if counts[label]]
    if other:
        lines.append(", ".join(other))
    expected = "\n".join(lines) or None
    actual = empty_queue_summary(facts, modes=modes, owner=owner, order=order)
    assert actual == expected
    assert (actual is None) == (not scope and not counts["to approve"])
    shuffled = facts.copy()
    random.Random(data).shuffle(shuffled)
    assert actual == empty_queue_summary(shuffled, modes=modes, owner=owner, order=order)


def test_unfinished_and_broken_todo_dependencies_are_excluded():
    """`choose` skips `todo` tickets with unfinished or broken dependencies, even when they outrank
    a ready ticket.
    """
    blocked = TicketFacts(
        "TASK-1",
        "work",
        "todo",
        "high",
        None,
        False,
        False,
        (DependencyFact("TASK-900", "unfinished"),),
    )
    broken = TicketFacts(
        "TASK-2",
        "work",
        "todo",
        "high",
        None,
        False,
        False,
        (DependencyFact("TASK-901", "broken", "missing"),),
    )
    ready = TicketFacts("TASK-3", "work", "todo", "low", None, False, False)
    assert choose((ready, blocked, broken), order=PICK_ORDER, priorities=CONFIG_PRIORITIES) == ready


@settings(max_examples=examples(300))
@example(
    [
        TicketFacts(
            "TASK-1",
            "work",
            "review",
            None,
            None,
            False,
            False,
            (DependencyFact("TASK-900", "broken", "missing"),),
        )
    ],
    None,
    None,
    PICK_ORDER,
)
@given(
    facts_strategy(),
    st.sampled_from((None, "work", "review")),
    st.sampled_from((None, "agent")),
    st.permutations(PICK_ORDER),
)
def test_choice_obeys_filters_and_independent_order(facts, mode, owner, order):
    # Shuffle so source ordering cannot accidentally satisfy ranking.
    """`choose` returns the top eligible ticket by status order, bug label, priority and ID,
    honouring the mode and owner filters.
    """
    random.Random(len(facts) * 173 + sum(map(len, (f.id for f in facts)))).shuffle(facts)
    selected = choose(
        tuple(facts),
        modes=(mode,) if mode else (),
        owner=owner,
        order=order,
        priorities=CONFIG_PRIORITIES,
    )
    expected = sorted(
        (fact for fact in facts if independently_choosable(fact, mode, owner)),
        key=lambda f: (
            order.index(f.status),
            "bug" not in f.labels,
            TEST_PRIORITY_RANK[f.priority],
            (f.id.rsplit("-", 1)[0], int(f.id.rsplit("-", 1)[1])),
        ),
    )
    assert selected == (expected[0] if expected else None)
    if selected is not None:
        assert independently_choosable(selected, mode, owner)


@settings(max_examples=examples(300))
@given(facts_strategy())
def test_dependency_marker_matches_independent_expectation(facts):
    """`dependency_marker` shows an active ticket's first broken dependency, or else its unfinished
    ones with dropped ones marked.
    """
    for fact in facts:
        expected = None
        if not fact.archived and fact.status != "done":
            broken = next((d for d in fact.dependencies if d.state == "broken"), None)
            unfinished = [
                d.reference + (" (dropped)" if d.status == "dropped" else "")
                for d in fact.dependencies
                if d.state == "unfinished"
            ]
            if broken:
                expected = f"💔 {fact.id} depends on {broken.reference}: {broken.error}"
            elif unfinished:
                expected = f"🔗 waits on {', '.join(unfinished)}"
        assert dependency_marker(fact) == expected


@settings(max_examples=examples(300))
@example(
    [
        TicketFacts(
            "TASK-1",
            "work",
            "todo",
            None,
            None,
            False,
            False,
            (DependencyFact("TASK-900", "unfinished", status="dropped"),),
        )
    ],
    False,
)
@given(facts_strategy(), st.booleans())
def test_explicit_owner_is_skip_reason(facts, include_owner):
    """`skip_reason` says why an active ticket is skipped (running, human, owner or dependency)."""
    for fact in facts:
        expected = None
        if not fact.archived and fact.status in TEST_STATUS_RANK:
            if fact.locked:
                expected = "🏃 running"
            elif fact.owner == "human":
                expected = "👤 human"
            elif include_owner and model_owner(fact) is not None:
                expected = f"🔒 held by {model_owner(fact)}: not in agent_commands"
            else:
                unfinished = [
                    d.reference + (" (dropped)" if d.status == "dropped" else "")
                    for d in fact.dependencies
                    if d.state == "unfinished"
                ]
                broken = next((d for d in fact.dependencies if d.state == "broken"), None)
                if broken:
                    expected = f"💔 {fact.id} depends on {broken.reference}: {broken.error}"
                elif unfinished:
                    expected = f"🔗 waits on {', '.join(unfinished)}"
        assert skip_reason(fact, include_owner=include_owner) == expected


@settings(max_examples=examples(200))
@given(facts_strategy())
def test_skip_reason_agrees_with_single_ticket_choice(facts):
    """`skip_reason` is empty exactly when `choose` would pick the ticket on its own, so `list` and
    `next` never disagree.
    """
    for fact in facts:
        if fact.status in {"review", "doing", "todo"} and not fact.archived:
            assert (skip_reason(fact) is None) == (
                choose((fact,), order=PICK_ORDER, priorities=CONFIG_PRIORITIES) == fact
            )
        if fact.status in {"done", "backlog", "blocked"}:
            assert skip_reason(fact) is None


@settings(max_examples=examples(150))
@given(eventual_facts(), st.sets(st.sampled_from(("bug", "cli", "bugs")), min_size=1))
def test_label_queue_is_order_preserving_filter(facts, labels):
    from types import SimpleNamespace
    from typing import cast
    from unittest.mock import patch

    import pytest

    from chitty.errors import NoNextTicket
    from chitty.store import Repo, next_queue

    repo = cast(Repo, SimpleNamespace(config=SimpleNamespace(priority_names=CONFIG_PRIORITIES)))
    stored = {
        fact.id: SimpleNamespace(
            id=TaskId.parse(fact.id),
            task=SimpleNamespace(frontmatter=SimpleNamespace(status=fact.status, title=fact.id)),
        )
        for fact in facts
    }
    snapshot = (facts, stored, PICK_ORDER, frozenset())
    with patch("chitty.store._queue_inputs", return_value=snapshot):
        try:
            full = next_queue(repo, modes=(), owner=None, count=100)
        except NoNextTicket:
            full = []
        by_id = {fact.id: fact for fact in facts}
        expected = [item for item in full if labels <= set(by_id[str(item.action.id)].labels)]
        if expected:
            assert (
                next_queue(repo, modes=(), owner=None, count=100, labels=tuple(labels)) == expected
            )
            assert (
                next_queue(repo, modes=(), owner=None, count=1, labels=tuple(labels))
                == expected[:1]
            )
        else:
            with pytest.raises(NoNextTicket):
                next_queue(repo, modes=(), owner=None, count=100, labels=tuple(labels))
