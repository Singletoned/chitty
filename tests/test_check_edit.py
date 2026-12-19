from datetime import UTC, date, datetime
from itertools import product

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.model import STATUSES as MODEL_STATUSES
from chitty.model import new_task
from chitty.run import claim_edit, fail_review_edit
from chitty.store import REVIEW_FAILURE_LIMIT, UNBLOCK_CLEAR_OWNER_STATUSES, Edit, check_edit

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


@example(["bob", None], "alice", "alice", 0)
@example(["alice"], "bob", "alice", 0)
@example(["alice"], None, "alice", 0)
@given(
    st.lists(st.one_of(st.none(), st.sampled_from(("alice", "bob", "carol"))), max_size=5),
    st.one_of(st.none(), st.sampled_from(("alice", "bob", "carol"))),
    st.sampled_from(("alice", "bob", "carol", "other")),
    st.integers(min_value=0, max_value=REVIEW_FAILURE_LIMIT - 1),
)
def test_submitter_can_withdraw_from_review(earlier_submitters, latest, actor, failures):
    task = make_task("review", ["Criterion"], None, [])
    when = datetime(2026, 1, 1, tzinfo=UTC)
    for _ in range(failures):
        task = task.with_history(when, "reviewer", "review", "doing")
    for submitter in [*earlier_submitters, latest]:
        if submitter is None:
            task = task.with_legacy_history(when.date(), "doing", "review")
        else:
            task = task.with_history(when, submitter, "doing", "review")
    edit = Edit(status="doing", note="Fixing the work")
    if latest == actor:
        check_edit(task, edit, actor)
        with pytest.raises(ChittyError, match="requires --note"):
            check_edit(task, Edit(status="doing"), actor)
    else:
        with pytest.raises(ChittyError):
            check_edit(task, edit, actor)


def test_review_refusal_lists_each_work_once():
    task = make_task("review", ["Criterion"], None, [])
    when = datetime(2026, 1, 1, tzinfo=UTC)
    for _ in range(2):
        task = task.with_history_event(when, "alice", "wrote the plan")
    task = task.with_history(when, "bob", "doing", "review")
    with pytest.raises(ChittyError) as error:
        check_edit(task, Edit(status="done", note="Reviewed:\n1: pass - verified"), "alice")
    assert str(error.value).count("wrote the plan") == 1


def test_direct_done_refusal_matrix():
    """Check every direct-done decision and combination of ticket properties."""
    from chitty.store import direct_done_refusal

    for previous_status in MODEL_STATUSES:
        if previous_status in {"review", "done"}:
            continue
        for human, human_owner, has_note, has_summary, has_criteria, has_branch in product(
            (False, True), repeat=6
        ):
            refusal = direct_done_refusal(
                previous_status,
                human=human,
                owner="human" if human_owner else "agent",
                has_note=has_note,
                has_summary=has_summary,
                has_criteria=has_criteria,
                has_branch=has_branch,
            )
            retry_refusal = direct_done_refusal(
                previous_status,
                human=human,
                owner="human" if human_owner else "agent",
                has_note=has_note,
                has_summary=has_summary,
                has_criteria=has_criteria,
                has_branch=has_branch,
                retry_landing=True,
            )
            if previous_status == "error" and has_note:
                assert retry_refusal is None
            else:
                assert retry_refusal == refusal
            if human and (
                (previous_status == "error" and has_note)
                or (previous_status in {"backlog", "to-plan", "planning"} and has_summary)
                or (human_owner and previous_status in {"todo", "doing"} and has_summary)
            ):
                assert refusal is None
            elif human and previous_status == "error":
                assert refusal is not None
                assert "--note" in refusal
                assert previous_status in refusal
            elif human and (
                previous_status in {"backlog", "to-plan", "planning"}
                or (human_owner and previous_status in {"todo", "doing"})
            ):
                assert refusal is not None
                assert "--summary" in refusal
                assert previous_status in refusal
            elif not human and previous_status == "backlog":
                if not has_summary:
                    assert refusal is not None and "--summary" in refusal
                elif has_criteria:
                    assert refusal is not None and "criteria" in refusal
                elif has_branch:
                    assert refusal is not None and "branch" in refusal
                else:
                    assert refusal is None
            else:
                assert refusal == "setting status done requires -s review first"


@given(
    st.sampled_from(tuple(MODEL_STATUSES)),
    st.sampled_from(("last", "other", "human")),
    st.lists(
        st.tuples(
            st.sampled_from(("planner-a", "planner-b", "human")),
            st.sampled_from(("planning", "todo")),
            st.integers(min_value=1, max_value=28),
        ),
        max_size=6,
    ),
)
def test_replanning_refused_for_other_planner(status, actor_kind, history):
    """Reopening planning on a planned ticket is refused for an agent other than the last planner,
    naming who and how to hand back, so planners don't clash.
    """
    task = make_task(status, [], None, [])
    claims = []
    for planner, destination, day in history:
        when = datetime(2026, 1, day, tzinfo=UTC)
        task = task.with_history(when, planner, "to-plan", destination)
        if destination == "planning":
            claims.append((when, planner))
    last = claims[-1] if claims else None
    actor = {
        "last": last[1] if last else "planner-a",
        "other": "different-planner",
        "human": "human",
    }[actor_kind]
    refused = bool(
        status in {"cold-read", "to-approve", "todo"}
        and last
        and last[1] != actor
        and actor != "human"
    )
    try:
        check_edit(task, Edit(status="planning"), actor, "TASK-1")
    except ChittyError as error:
        assert refused or status in {"doing", "review"}
        if refused:
            assert last is not None
            assert last[1] in str(error)
            assert last[0].strftime("%Y-%m-%dT%H:%M:%SZ") in str(error)
            assert "chitty edit TASK-1 -s to-plan --note" in str(error)
    else:
        assert not refused and status not in {"doing", "review"}


def expected_owner_no_history(previous_status, new_status, current_owner, edit_owner):
    clears = (previous_status in {"doing", "review"} and new_status == "to-plan") or (
        edit_owner is None
        and (
            (
                previous_status == "blocked"
                and current_owner == "human"
                and new_status in UNBLOCK_CLEAR_OWNER_STATUSES
            )
            or (new_status == "review" and previous_status != "review")
        )
    )
    return "" if clears else edit_owner


@example("backlog", "review", None, None)
@example("blocked", "cold-read", "human", None)
@example("blocked", "review", "human", None)
@given(
    st.sampled_from(tuple(s for s in MODEL_STATUSES if s not in {"doing", "review"})),
    st.one_of(st.none(), st.sampled_from(tuple(MODEL_STATUSES))),
    st.sampled_from((None, "human", "untestable", "agent")),
    st.sampled_from((None, "", "human", "agent")),
)
def test_unblocking_clears_human_owner(previous_status, new_status, current_owner, edit_owner):
    """Unblocking a human-owned ticket clears the owner unless the edit sets one, so it returns to
    the agent queue.
    """
    task = make_task(previous_status, [], current_owner, [])
    result = check_edit(task, Edit(status=new_status, owner=edit_owner, note="Reason"), "reviewer")
    assert result.owner == expected_owner_no_history(
        previous_status, new_status, current_owner, edit_owner
    )


@example("doing", "to-plan", None, "agent")
@example("doing", "to-plan", None, None)
@example("doing", "review", "agent", None)
@given(
    st.sampled_from(tuple(MODEL_STATUSES)),
    st.one_of(st.none(), st.sampled_from(tuple(MODEL_STATUSES))),
    st.sampled_from((None, "human", "untestable", "agent")),
    st.sampled_from((None, "", "agent")),
)
def test_entering_review_clears_owner(previous_status, new_status, current_owner, edit_owner):
    task = make_task(previous_status, [], current_owner, [])
    edit = Edit(status=new_status, owner=edit_owner, note="Reviewed: reason", skip_verdicts=True)
    if previous_status in {"doing", "review"} and new_status == "planning":
        with pytest.raises(ChittyError):
            check_edit(task, edit, "reviewer")
        return
    result = check_edit(task, edit, "reviewer")
    assert result.owner == expected_owner_no_history(
        previous_status, new_status, current_owner, edit_owner
    )


@given(
    TEXT.filter(lambda value: value != "human"),
    TEXT,
    st.sampled_from(("planning", "backlog", "todo")),
    st.booleans(),
)
def test_planning_claim(claimant, other, status, releasing):
    """Only the claimant or a human may act on a ticket in `planning`, unless releasing it, so two
    planners never plan it at once.
    """
    from chitty.model import claim_refusal

    if other in (claimant, "human"):
        other = claimant + "other"
    task = make_task(status, [], None, [])
    unclaimed = task.with_history(datetime(2026, 1, 1, tzinfo=UTC), claimant, "todo", "doing")
    claimed = unclaimed.with_history(
        datetime(2026, 1, 1, tzinfo=UTC), claimant, "backlog", "planning"
    )
    for actor in (claimant, other, "human"):
        assert claim_refusal("TASK-1", unclaimed, actor, releasing) is None
        result = claim_refusal("TASK-1", claimed, actor, releasing)
        if status == "planning" and actor == other and not releasing:
            assert result is not None
            assert result is not None
            assert f"being planned by {claimant}" in result
        else:
            assert result is None


@given(
    st.lists(
        st.tuples(
            st.sampled_from(("planner-a", "planner-b", "human")),
            st.sampled_from(("planning", "todo", "to-plan")),
            st.datetimes(
                min_value=datetime(2000, 1, 1),
                max_value=datetime(2100, 12, 31, 23, 59, 59),
                timezones=st.just(UTC),
            ).map(lambda value: value.replace(microsecond=0)),
        ),
        max_size=8,
    ),
    st.sampled_from(("planner-a", "planner-b", "human", "other")),
)
def test_planning_claim_names_time_and_takeover(history, actor):
    from chitty.model import claim_refusal

    task = make_task("planning", [], None, [])
    # Guarantee a claim while allowing later entries to supersede it in file order.
    history = [("planner-a", "planning", datetime(2026, 1, 1, tzinfo=UTC)), *history]
    for planner, destination, when in history:
        task = task.with_history(when, planner, "to-plan", destination)
    claimant, _, when = next(entry for entry in reversed(history) if entry[1] == "planning")
    if actor == claimant or actor == "human":
        expected = None
    else:
        timestamp = when.strftime("%Y-%m-%dT%H:%M:%SZ")
        expected = (
            f"TASK-1 is being planned by {claimant}, who claimed it at {timestamp}; "
            "leave it alone, or take it over with `chitty edit TASK-1 -s to-plan "
            "--note <reason> && chitty edit TASK-1 -s planning`"
        )
    assert claim_refusal("TASK-1", task, actor, releasing=False) == expected


@given(tasks(statuses=st.just("todo")))
def test_claim_edit_is_accepted_for_every_todo_task(task):
    """The runner's claim edit passes validation for any `todo` ticket, so `chitty run` can always
    start work.
    """
    assert check_edit(task, claim_edit(), "fresh-reviewer").status == "doing"


@given(tasks(statuses=st.just("review")))
def test_fail_review_edit_is_accepted_for_every_review_task(task):
    """The runner's review-failure edit passes validation for any `review` ticket, so a failed
    review is always recorded.
    """
    edit = fail_review_edit("Review failed: generated failure.")
    assert check_edit(task, edit, "fresh-reviewer").status in {"doing", "blocked"}


@given(st.lists(TEXT, max_size=6), st.booleans(), st.booleans())
def test_done_review_requires_reviewed_note_and_all_pass_verdicts(criteria, reviewed, passing):
    """`review` → `done` needs a `Reviewed:` note with a pass for every criterion, so nothing lands
    unchecked.
    """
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
        assert not accepted
    else:
        assert accepted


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
def test_defect_line_counts_as_a_review_failure(verdicts, extras, status):
    """A non-empty `defect: fail -` line fails the review like a failed criterion, so reviewers can
    block on defects outside the criteria.
    """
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
        assert not accepted
    else:
        assert accepted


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
def test_landing_and_review_failures_escalate(transitions, status):
    """Review and landing failures since the last block escalate to a human-owned `blocked` at the
    limit, so tickets can't cycle forever.
    """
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
    assert result.status == ("blocked" if failures >= REVIEW_FAILURE_LIMIT else "doing")
    if failures >= REVIEW_FAILURE_LIMIT:
        assert result.owner == "human"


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
def test_planning_returns_escalate_since_last_block(transitions, status, summary):
    """The third return to planning since the last block escalates to a human with a summary, so
    unplannable tickets stop bouncing.
    """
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
        assert (result.status, result.owner, result.summary) == ("to-plan", "", summary)
    else:
        assert (result.status, result.owner) == ("blocked", "human")
        assert "Escalated" in result.notes[-1]
        if summary:
            assert result.summary == summary
        else:
            assert result.summary is not None
            assert str(count) in result.summary
            assert "reason" in result.summary


@given(
    st.integers(min_value=0, max_value=5),
    st.one_of(st.none(), st.just(""), TEXT),
    st.booleans(),
)
def test_review_escalation_summary(failures, summary, has_note):
    """An escalation at the review-failure limit fills in a summary with the count and cause unless
    one is given, so the human sees why.
    """
    task = make_task("done", [], None, [])
    for _ in range(failures):
        task = task.with_history(datetime(2026, 1, 1, tzinfo=UTC), "other", "review", "doing")
    result = check_edit(
        task,
        Edit(status="doing", notes=("\n  cause\nother",) if has_note else (), summary=summary),
        "fresh",
    )
    if failures + 1 < REVIEW_FAILURE_LIMIT or summary:
        assert result.summary == summary
    else:
        assert result.summary is not None
        assert str(failures + 1) in result.summary
        if has_note:
            assert "cause" in result.summary


def test_landing_failure_is_not_a_review_transition():
    """A landing failure (`done` → `doing`) skips the reviewer-independence check, so the runner can
    record it whoever reviewed.
    """
    task = make_task("done", [], None, []).with_history(
        datetime(2026, 1, 1, tzinfo=UTC), "fresh-reviewer", "doing", "review"
    )
    edit = Edit(
        status="doing",
        note="Review failed (integration): x",
        skip_verdicts=True,
        skip_current_version=True,
    )
    assert check_edit(task, edit, "fresh-reviewer").status == "doing"
