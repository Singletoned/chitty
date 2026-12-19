---
title: 'Human ticket: close from `todo` or `doing` in one step'
status: done
created: 2026-12-17
moved_from: TASK-JGF5Z8
---

## Description

A ticket owned by `human` is work the person does themselves. Once they have done it, closing it from `todo` or `doing` takes two commands when review is on: `-s review`, then `-s done --human --note "Reviewed: ..."`. The review step only makes the person approve their own work. In make-mate on 2026-12-17 closing such a ticket took four tries, and a `chitty land` between the steps landed the half-done state.

Change: `chitty edit <ID> -s done --human --summary "<reason>"` closes a ticket in `todo` or `doing` whose stored owner (before this edit) is `human`, as it already does for `backlog`, `to-plan` and `planning`. Without `--summary` it is refused with the same message those statuses give, naming the current status. The decision belongs in `direct_done_refusal` in `src/chitty/store.py`, which takes the owner as a new input.

Out of scope:

- The new `todo`/`doing` shortcut for any other owner, including tickets labelled `untestable` (TASK-10436 removed their shortcut on purpose; they still need review).
- The edit without `--human`: it keeps its current refusal.
- Existing direct-done rules (`error`, `backlog`, `to-plan`, `planning`, retry landing), `review → done` and the `/review` page.
- Guide text: none is needed.

## Acceptance Criteria

- [x] `tests/test_check_edit.py::test_direct_done_refusal_matrix` also varies whether the owner is `human`. It keeps its existing expected-result branches and adds: with `human`, owner `human`, `previous_status` in `{"todo", "doing"}` and `has_summary`, the result is `None`; the same without a summary gives a message naming `--summary` and the status. Fails without the change.
- [x] `tests/test_edit_human.py::test_direct_done_cases` covers, for `todo` and `doing`: a ticket owned by `human` moves to `done` with `chitty edit <ID> -s done --human --summary "Done."` (exit 0; the file has `status: done`, the summary, and `human <status> → done`), also when the same command passes `--owner <agent>`; omitting `--human` or `--summary`, the same ticket owned by an agent, or an agent-owned ticket closed with `--owner human` in the same command, exits 1 and leaves the status unchanged. The existing case refusing an `untestable` `todo` ticket stays. Fails without the change. Regression tests: `tests/test_edit_human.py::test_agent_closes_backlog_ticket_as_done` and `tests/test_edit_human.py::test_error_to_done_rejects_whitespace_note` pass; `make check` passes.

## Plan

Extend the direct-done decision matrix and CLI cases first, verify they fail, then pass the stored owner into the decision and allow the human-owned todo/doing shortcut. Run focused regressions and project checks.

## Notes

### 2026-12-19T22:42:05Z plucky-jade-adder

Before the fix, the focused matrix failed because owner was not accepted, and CLI cases failed for both human-owned statuses with the review-first refusal instead of allowing closure or requesting a summary.

### 2026-12-19T22:54:48Z lively-ginger-quail

Reviewed: direct closure uses the owner stored before the edit.
1: pass - test_direct_done_refusal_matrix passes; with branch tests applied to the merge base, pytest fails with unexpected keyword argument owner.
2: pass - test_direct_done_cases and both named regression tests pass; on the merge base, pytest reports review-first refusals for human-owned todo and doing cases and fails the missing-summary message assertions. make check passes.

## Summary

Human-owned todo and doing tickets can be closed directly by a human with a summary, using the owner stored before the edit. Focused decision matrix and CLI cases pass, including existing direct-done regressions; make check passes.

## History

- 2026-12-17T20:20:59Z able-zinc-jay → backlog
- 2026-12-17T20:20:59Z able-zinc-jay: changed notes
- 2026-12-17T20:22:33Z able-zinc-jay: changed title, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-JGF5Z8
- 2026-12-17T20:30:45Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:13:49Z plan-loop: changed owner
- 2026-12-17T22:13:49Z plan-loop to-plan → planning
- 2026-12-18T15:19:18Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-18T15:19:25Z plan-loop planning → cold-read
- 2026-12-18T15:19:57Z plan-loop: cold read
- 2026-12-18T15:20:04Z plan-loop cold-read → planning
- 2026-12-18T15:20:20Z plan-loop: changed description, acceptance criteria
- 2026-12-18T15:20:28Z plan-loop planning → cold-read
- 2026-12-18T15:21:03Z plan-loop: cold read
- 2026-12-18T15:21:09Z plan-loop cold-read → planning
- 2026-12-18T15:21:27Z plan-loop planning → cold-read
- 2026-12-18T15:21:56Z plan-loop: cold read
- 2026-12-18T15:21:58Z plan-loop cold-read → planning
- 2026-12-18T15:22:06Z plan-loop: changed acceptance criteria
- 2026-12-18T15:22:09Z plan-loop planning → cold-read
- 2026-12-18T15:22:31Z plan-loop: cold read
- 2026-12-18T15:22:32Z plan-loop cold-read → planning
- 2026-12-18T15:22:36Z plan-loop planning → to-approve
- 2026-12-18T15:22:55Z plan-loop: changed owner
- 2026-12-19T19:01:27Z human to-approve → todo
- 2026-12-19T22:35:52Z plucky-jade-adder todo → doing
- 2026-12-19T22:40:59Z plucky-jade-adder: ran work with agent_command
- 2026-12-19T22:41:11Z plucky-jade-adder: wrote the plan
- 2026-12-19T22:42:05Z plucky-jade-adder: changed notes
- 2026-12-19T22:43:21Z plucky-jade-adder: changed summary
- 2026-12-19T22:48:17Z plucky-jade-adder: changed owner
- 2026-12-19T22:48:17Z plucky-jade-adder doing → review
- 2026-12-19T22:53:40Z lively-ginger-quail: ran review with agent_command
- 2026-12-19T22:54:48Z lively-ginger-quail: changed notes; ticked acceptance criteria
- 2026-12-19T22:54:48Z lively-ginger-quail review → done
