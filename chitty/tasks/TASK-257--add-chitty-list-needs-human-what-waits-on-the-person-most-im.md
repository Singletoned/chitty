---
title: "Add `chitty list --needs-human`: what waits on the person, most important first"
status: done
labels:
  - plan-next
  - epic:TASK-10153
created: 2026-11-11
---

## Description

The person has no single place to see what is waiting on them. Today they combine `chitty list -s to-approve`, `chitty list -c human` and a scan for `blocked` and `error` tickets. Decided while planning (2026-12-01; cheap to change): add a `chitty list` option rather than a new command, and rank by a fixed status order, since `to-approve`, `blocked` and `error` are exactly the statuses that wait on a person.

Add `chitty list --needs-human` (`list_` in `src/chitty/cli.py`). It lists active tickets for which a new pure function `needs_human(status, context, owner) -> bool` in `src/chitty/selection.py` is true:

- status is `error`, `blocked` or `to-approve`, in any context; or
- status is in `DEFAULT_LIST_STATUSES` and the ticket is the person's work: context `human`, owner `human`, or owner `UNTESTABLE_OWNER` (`untestable`; the person has a strong agent do those, see `docs/plan/pipeline-and-feedback.md`). Locks and conflicts do not matter.

Order rows with the existing `ordered()` in `src/chitty/store.py`, passing the fixed status order `NEEDS_HUMAN_ORDER = ("error", "blocked", "to-approve", "to-plan", "planning", "cold-read", "todo", "doing", "review")` (a module constant in `src/chitty/selection.py`): within a status, `bug` first, then priority, as for every list. So a stuck runner comes first, then work only the person can unblock, then approvals that feed the runner, then the person's own tickets.

In `list_`, select statuses `NEEDS_HUMAN_ORDER`, then keep only tickets where `needs_human` is true; `-c`, `-l`, `--owner`, `--search` and `--json` still apply. `--needs-human` with `-s` or `--all` is a usage error (`click.UsageError`), because it chooses the statuses itself. Row format is unchanged.

Out of scope: the MCP `list` tool, planning-loop records in `var/plan-loop/` (its page already shows them), `chitty list --blockers` (TASK-66), and reading errors from Sump (TASK-256 turns them into tickets).

Add the tests to a new `tests/test_list_needs_human.py::TestListNeedsHuman`, inheriting `RepoTestCase`. Stub `needs_human` and `NEEDS_HUMAN_ORDER` first so the tests fail on behaviour, not at import.

## Acceptance Criteria

- [x] `tests/test_list_needs_human.py::TestListNeedsHuman::test_lists_exactly_tickets_needing_a_person`: property test with Hypothesis. It generates tickets in contexts `tasks` and `human`, with any status from `STATUSES`, owner unset, `human`, `untestable` or another name, and optional `bug` label and priority. `chitty list --needs-human --json` lists exactly the tickets for which `needs_human` is true, each once, and the key (index in `NEEDS_HUMAN_ORDER`, not `bug`, priority rank) never decreases down the list.
- [x] `tests/test_list_needs_human.py::TestListNeedsHuman::test_needs_human_rule`: `needs_human` is true for `error`, `blocked` and `to-approve` in any context with any owner; true for `todo` in context `human`, `planning` owned by `human`, and `todo` owned by `untestable`; false for `todo` and `planning` in `tasks` owned by `plan-loop`, `review` with no owner, and `done` or `backlog` in context `human`.
- [x] `tests/test_list_needs_human.py::TestListNeedsHuman::test_rejects_status_and_all`: `chitty list --needs-human -s todo` and `chitty list --needs-human --all` exit with status 2 and an error naming `--needs-human`.

## Plan

Strengthen the incompatible-option test to assert the specific conflict error, demonstrate failure against pre-feature code, then run formatting and checks and return for review.

## Notes

### 2026-12-01T23:54:03Z daring-violet-yellowhammer

Before implementation the new property test failed because --needs-human did not exist, and the rule test failed against the stub; both pass with the implementation.

### 2026-12-02T00:02:10Z upbeat-ebony-jay

Review failed (tests): The incompatible-option test passes before the feature exists, so it does not establish the requested behavior. Assert the specific incompatibility error (and verify the test fails against the pre-change code).
1: pass - make check passed; in a merge-base worktree with selection stubs, pytest test_lists_exactly_tickets_needing_a_person failed with No such option --needs-human.
2: pass - make check passed; the same baseline pytest run failed test_needs_human_rule with False is not true.
3: fail - Baseline pytest test_rejects_status_and_all passed: Click's unknown-option error already exits 2 and mentions --needs-human. Require the error to identify the conflicting options so the test fails without the change.

### 2026-12-02T00:08:05Z daring-khaki-eel

The strengthened incompatible-option test fails for both -s todo and --all against the pre-feature merge base with selection stubs: Click reports an unknown option instead of the conflict. Both pass with the implementation; make check passed.

### 2026-12-02T00:16:09Z quick-umber-stoat

Reviewed: implementation and complete diff checked; make check passed (1540 tests).
1: pass - property test passes in make check; merge-base pytest with selection stubs failed with No such option --needs-human.
2: pass - rule test passes in make check; merge-base pytest with selection stubs failed with False is not true.
3: pass - both conflict subtests pass in make check; merge-base pytest failed both because it reported No such option instead of the conflict, resolving the earlier review finding.

## Summary

Added list --needs-human with fixed ordering and existing filters. Strengthened conflict tests after review; both reject cases fail before the feature and pass with it. make check passed.

## History

- 2026-11-11T10:02:53Z jolly-heron → backlog
- 2026-11-30T20:29:52Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:06Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:26Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T21:57:31Z plan-loop: changed owner
- 2026-12-01T21:57:31Z plan-loop to-plan → planning
- 2026-12-01T21:58:57Z plan-loop: changed title, description, acceptance criteria
- 2026-12-01T21:58:57Z plan-loop planning → cold-read
- 2026-12-01T21:59:49Z plan-loop: changed description, acceptance criteria
- 2026-12-01T21:59:49Z plan-loop cold-read → planning
- 2026-12-01T21:59:54Z plan-loop planning → to-approve
- 2026-12-01T22:01:58Z human: changed owner
- 2026-12-01T22:01:58Z human to-approve → todo
- 2026-12-01T23:48:03Z daring-violet-yellowhammer todo → doing
- 2026-12-01T23:50:21Z daring-violet-yellowhammer: wrote the plan
- 2026-12-01T23:54:03Z daring-violet-yellowhammer: changed notes, summary; ticked acceptance criteria
- 2026-12-01T23:56:10Z daring-violet-yellowhammer doing → review
- 2026-12-02T00:02:10Z upbeat-ebony-jay: changed acceptance criteria, notes
- 2026-12-02T00:02:10Z upbeat-ebony-jay review → doing
- 2026-12-02T00:05:28Z daring-khaki-eel: wrote the plan
- 2026-12-02T00:08:05Z daring-khaki-eel: changed notes, summary
- 2026-12-02T00:10:09Z daring-khaki-eel doing → review
- 2026-12-02T00:16:09Z quick-umber-stoat: changed notes; ticked acceptance criteria
- 2026-12-02T00:16:09Z quick-umber-stoat review → done
