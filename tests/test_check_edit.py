import unittest
from datetime import UTC, date, datetime

from hypothesis import example, given
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.model import STATUSES as MODEL_STATUSES
from chitty.model import new_task
from chitty.run import claim_edit, fail_review_edit
from chitty.store import REVIEW_FAILURE_LIMIT, Edit, check_edit

STATUSES = st.sampled_from(("backlog", "todo", "doing", "blocked", "review", "done"))
TEXT = st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=12)


def make_task(status, criteria, owner, notes):
    task = new_task(
        "Generated task",
        date(2026, 1, 1),
        "Description.",
        criteria,
        {"status": status, **({"owner": owner} if owner else {})},
    )
    for note in notes:
        task = task.with_note(note)
    return task


@st.composite
def tasks(draw, statuses=STATUSES):
    status = draw(statuses)
    criteria = draw(st.lists(TEXT, max_size=6))
    owner = draw(st.one_of(st.none(), TEXT))
    notes = draw(st.lists(TEXT, max_size=3))
    return make_task(status, criteria, owner, notes)


class TestDirectDoneRefusal(unittest.TestCase):
    @given(
        st.sampled_from(tuple(s for s in MODEL_STATUSES if s not in {"review", "done"})),
        st.booleans(),
        st.booleans(),
        st.booleans(),
        st.booleans(),
    )
    def test_direct_done_refusal_matrix(
        self, previous_status, human, has_note, has_summary, untestable
    ):
        from chitty.store import direct_done_refusal

        refusal = direct_done_refusal(
            previous_status,
            human=human,
            has_note=has_note,
            has_summary=has_summary,
            untestable=untestable,
        )
        if human and (
            (previous_status == "error" and has_note)
            or (previous_status in {"backlog", "to-plan", "planning"} and has_summary)
            or (untestable and previous_status in {"todo", "doing"} and has_summary)
        ):
            self.assertIsNone(refusal)
        elif human and previous_status == "error":
            assert refusal is not None
            self.assertIn("--note", refusal)
            self.assertIn(previous_status, refusal)
        elif human and (
            previous_status in {"backlog", "to-plan", "planning"}
            or (untestable and previous_status in {"todo", "doing"})
        ):
            assert refusal is not None
            self.assertIn("--summary", refusal)
            self.assertIn(previous_status, refusal)
        elif not human and untestable and previous_status in {"todo", "doing"}:
            assert refusal is not None
            self.assertIn("--human", refusal)
            self.assertIn("--summary", refusal)
            self.assertNotEqual(refusal, "setting status done requires -s review first")
        else:
            self.assertEqual(refusal, "setting status done requires -s review first")


class TestCheckEdit(unittest.TestCase):
    @example("blocked", "cold-read", "human", None)
    @given(
        st.sampled_from(tuple(s for s in MODEL_STATUSES if s not in {"doing", "review"})),
        st.one_of(st.none(), st.sampled_from(tuple(MODEL_STATUSES))),
        st.sampled_from((None, "human", "untestable", "agent")),
        st.sampled_from((None, "", "human", "agent")),
    )
    def test_unblocking_clears_human_owner(
        self, previous_status, new_status, current_owner, edit_owner
    ):
        task = make_task(previous_status, [], current_owner, [])
        result = check_edit(
            task, Edit(status=new_status, owner=edit_owner, note="Reason"), "reviewer"
        )
        clears = (
            previous_status == "blocked"
            and current_owner == "human"
            and edit_owner is None
            and new_status
            in {"backlog", "to-plan", "planning", "cold-read", "to-approve", "todo", "doing"}
        )
        self.assertEqual(result.owner, "" if clears else edit_owner)

    @given(
        TEXT.filter(lambda value: value != "human"),
        TEXT,
        st.sampled_from(("planning", "backlog", "todo")),
        st.booleans(),
    )
    def test_planning_claim(self, claimant, other, status, releasing):
        from chitty.model import claim_refusal

        if other in (claimant, "human"):
            other = claimant + "other"
        task = make_task(status, [], None, [])
        unclaimed = task.with_history(datetime(2026, 1, 1, tzinfo=UTC), claimant, "todo", "doing")
        claimed = unclaimed.with_history(
            datetime(2026, 1, 1, tzinfo=UTC), claimant, "backlog", "planning"
        )
        for actor in (claimant, other, "human"):
            self.assertIsNone(claim_refusal("TASK-1", unclaimed, actor, releasing))
            result = claim_refusal("TASK-1", claimed, actor, releasing)
            if status == "planning" and actor == other and not releasing:
                self.assertIsNotNone(result)
                assert result is not None
                self.assertIn(f"being planned by {claimant}", result)
            else:
                self.assertIsNone(result)

    @given(tasks(statuses=st.just("todo")))
    def test_claim_edit_is_accepted_for_every_todo_task(self, task):
        self.assertEqual(check_edit(task, claim_edit(), "fresh-reviewer").status, "doing")

    @given(tasks(statuses=st.just("review")))
    def test_fail_review_edit_is_accepted_for_every_review_task(self, task):
        edit = fail_review_edit("Review failed: generated failure.")
        self.assertIn(check_edit(task, edit, "fresh-reviewer").status, {"doing", "blocked"})

    @given(st.lists(TEXT, max_size=6), st.booleans(), st.booleans())
    def test_done_review_requires_reviewed_note_and_all_pass_verdicts(
        self, criteria, reviewed, passing
    ):
        task = make_task("review", criteria, None, [])
        verdicts = [
            f"{index}: {'pass' if passing else 'fail'} - checked"
            for index in range(1, len(criteria) + 1)
        ]
        note = "Reviewed: generated review.\n" + "\n".join(verdicts) if reviewed else "Not a review"
        edit = Edit(status="done", note=note)
        accepted = reviewed and (passing or not criteria)
        try:
            check_edit(task, edit, "fresh-reviewer")
        except ChittyError:
            self.assertFalse(accepted)
        else:
            self.assertTrue(accepted)

    @given(
        st.lists(st.sampled_from(("pass", "fail")), min_size=1, max_size=5),
        st.lists(
            st.one_of(
                TEXT.map(lambda reason: f"defect: fail - {reason}"),
                st.sampled_from(("defect: fail - ", "Defect: fail - x", "defect: pass - x")),
            ),
            max_size=3,
        ),
        st.sampled_from(("doing", "to-plan", "done")),
    )
    def test_defect_line_counts_as_a_review_failure(self, verdicts, extras, status):
        task = make_task("review", ["criterion"] * len(verdicts), None, [])
        lines = [f"{i}: {verdict} - x" for i, verdict in enumerate(verdicts, 1)]
        note = "Reviewed: generated review.\n" + "\n".join(lines + extras)
        has_failure = "fail" in verdicts or any(
            line.startswith("defect: fail - ") and line.removeprefix("defect: fail - ").strip()
            for line in extras
        )
        accepted = (status != "done") == bool(has_failure)
        try:
            check_edit(task, Edit(status=status, note=note), "fresh-reviewer")
        except ChittyError:
            self.assertFalse(accepted)
        else:
            self.assertTrue(accepted)

    @given(
        st.lists(
            st.sampled_from(
                (
                    ("review", "doing"),
                    ("done", "doing"),
                    ("doing", "review"),
                    ("review", "done"),
                    ("doing", "blocked"),
                    ("blocked", "doing"),
                )
            ),
            max_size=8,
        ),
        st.sampled_from(("review", "done")),
    )
    def test_landing_and_review_failures_escalate(self, transitions, status):
        task = make_task(status, [], None, [])
        when = datetime(2026, 1, 1, tzinfo=UTC)
        failures = 1
        for old, new in transitions:
            task = task.with_history(when, "other-reviewer", old, new)
            if new == "blocked":
                failures = 1
            elif (old, new) in (("review", "doing"), ("done", "doing")):
                failures += 1
        result = check_edit(
            task, fail_review_edit("Review failed: generated failure."), "fresh-reviewer"
        )
        self.assertEqual(result.status, "blocked" if failures >= REVIEW_FAILURE_LIMIT else "doing")
        if failures >= REVIEW_FAILURE_LIMIT:
            self.assertEqual(result.owner, "human")

    @given(
        st.lists(
            st.sampled_from(
                (
                    ("doing", "planning"),
                    ("review", "planning"),
                    ("doing", "to-plan"),
                    ("review", "to-plan"),
                    ("doing", "blocked"),
                    ("blocked", "doing"),
                )
            ),
            max_size=9,
        ),
        st.sampled_from(("doing", "review")),
        st.one_of(st.none(), st.just(""), TEXT),
    )
    def test_planning_returns_escalate_since_last_block(self, transitions, status, summary):
        task = make_task(status, [], None, [])
        count = 1
        for old, new in transitions:
            task = task.with_history(datetime(2026, 1, 1, tzinfo=UTC), "other", old, new)
            if new == "blocked":
                count = 1
            elif old in {"doing", "review"} and new in {"planning", "to-plan"}:
                count += 1
        result = check_edit(
            task, Edit(status="to-plan", note="\n reason\nmore", summary=summary), "fresh"
        )
        if count < 3:
            self.assertEqual(
                (result.status, result.owner, result.summary), ("to-plan", "", summary)
            )
        else:
            self.assertEqual((result.status, result.owner), ("blocked", "human"))
            self.assertIn("Escalated", result.notes[-1])
            if summary:
                self.assertEqual(result.summary, summary)
            else:
                assert result.summary is not None
                self.assertIn(str(count), result.summary)
                self.assertIn("reason", result.summary)

    @given(
        st.integers(min_value=0, max_value=5),
        st.one_of(st.none(), st.just(""), TEXT),
        st.booleans(),
    )
    def test_review_escalation_summary(self, failures, summary, has_note):
        task = make_task("done", [], None, [])
        for _ in range(failures):
            task = task.with_history(datetime(2026, 1, 1, tzinfo=UTC), "other", "review", "doing")
        result = check_edit(
            task,
            Edit(status="doing", notes=("\n  cause\nother",) if has_note else (), summary=summary),
            "fresh",
        )
        if failures + 1 < REVIEW_FAILURE_LIMIT or summary:
            self.assertEqual(result.summary, summary)
        else:
            assert result.summary is not None
            self.assertIn(str(failures + 1), result.summary)
            if has_note:
                self.assertIn("cause", result.summary)

    def test_landing_failure_is_not_a_review_transition(self):
        task = make_task("done", [], None, []).with_history(
            datetime(2026, 1, 1, tzinfo=UTC), "fresh-reviewer", "doing", "review"
        )
        edit = Edit(
            status="doing",
            note="Review failed (integration): x",
            skip_verdicts=True,
            skip_current_version=True,
        )
        self.assertEqual(check_edit(task, edit, "fresh-reviewer").status, "doing")

    @given(st.integers(min_value=0, max_value=5))
    def test_failed_reviews_escalate_at_the_limit(self, failures):
        task = make_task("review", [], None, [])
        when = datetime(2026, 1, 1, tzinfo=UTC)
        for _ in range(failures):
            task = task.with_history(when, "other-reviewer", "review", "doing")
        result = check_edit(
            task,
            fail_review_edit("Review failed: generated failure."),
            "fresh-reviewer",
        )
        if failures + 1 < REVIEW_FAILURE_LIMIT:
            self.assertEqual(result.status, "doing")
        else:
            self.assertEqual(result.status, "blocked")
            self.assertEqual(result.owner, "human")
