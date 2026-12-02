import unittest
from dataclasses import replace

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.ids import TaskId
from chitty.selection import (
    DependencyFact,
    TicketFacts,
    choose,
    held_up,
    priority_rank,
    skip_reason,
)
from tests import examples

PRIORITIES = ("high", "medium", "", "low")


@st.composite
def fact_sets(draw):
    count = draw(st.integers(1, 7))
    facts = []
    for n in range(1, count + 1):
        deps = draw(
            st.lists(
                st.tuples(
                    st.integers(1, count),
                    st.sampled_from(("done", "unfinished", "broken")),
                    st.booleans(),
                ),
                max_size=7,
            )
        )
        facts.append(
            TicketFacts(
                f"TASK-{n}",
                "tasks",
                draw(st.sampled_from(("todo", "doing", "review", "done", "planning"))),
                draw(st.sampled_from(("high", "medium", "low", None, "other"))),
                None,
                draw(st.booleans()),
                False,
                tuple(
                    DependencyFact(f"{'task' if lower else 'TASK'}-{target}", state)
                    for target, state, lower in deps
                ),
                draw(st.sampled_from(((), ("bug",)))),
            )
        )
    return tuple(facts)


class TestPropertyHeldUp(unittest.TestCase):
    @settings(max_examples=examples(300))
    @given(fact_sets(), st.data())
    def test_held_up_matches_reachability(self, facts, data):
        expected = {f.id: set() for f in facts}
        by_id = {f.id: f for f in facts}
        for waiting in facts:
            pending = [waiting.id]
            visited = set()
            while pending:
                current = pending.pop()
                if current in visited:
                    continue
                visited.add(current)
                fact = by_id[current]
                if fact.archived or fact.status == "done":
                    continue
                for dep in fact.dependencies:
                    target = str(TaskId.parse(dep.reference))
                    if dep.state == "unfinished":
                        if target != waiting.id:
                            expected[target].add(waiting.id)
                        pending.append(target)
        actual = held_up(facts)
        self.assertEqual(actual, {key: frozenset(value) for key, value in expected.items()})
        self.assertEqual(actual, held_up(data.draw(st.permutations(facts))))

    @settings(max_examples=examples(300))
    @given(fact_sets())
    def test_choose_ranks_by_effective_priority(self, facts):
        def pick(items):
            held = held_up(items)
            priorities = {f.id: f.priority for f in items}
            return choose(items, held=held, priority_of=priorities, priorities=PRIORITIES), held

        clean = tuple(replace(f, dependencies=()) for f in facts)
        selected, _ = pick(clean)
        candidates = [
            f
            for f in clean
            if not f.archived and f.status in ("review", "doing", "todo") and skip_reason(f) is None
        ]
        expected = min(
            candidates,
            key=lambda f: (
                ("review", "doing", "todo").index(f.status),
                "bug" not in f.labels,
                priority_rank(f.priority, PRIORITIES),
                TaskId.parse(f.id),
            ),
            default=None,
        )
        self.assertEqual(selected, expected)

        selected, held = pick(facts)
        if selected is None:
            return
        priorities = {f.id: f.priority for f in facts}

        def rank(f):
            return min(priority_rank(priorities[i], PRIORITIES) for i in held[f.id] | {f.id})

        for candidate in facts:
            if (
                not candidate.archived
                and candidate.status == selected.status
                and ("bug" in candidate.labels) == ("bug" in selected.labels)
                and skip_reason(candidate) is None
            ):
                self.assertLessEqual(
                    (rank(selected), -len(held[selected.id])),
                    (rank(candidate), -len(held[candidate.id])),
                )
