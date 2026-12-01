---
title: Let `--human` close `untestable` tickets from `todo` or `doing` with `--summary`
status: done
labels:
  - epic:TASK-10148
priority: medium
created: 2026-11-25
moved_from: TASK-W8FA7M
---

## Description

### Why

`untestable` tickets skip work review (`docs/plan/pipeline-and-feedback.md`): a person has a strong agent make the change and lands it. Chitty still refuses `chitty edit <ID> -s done` from `todo` or `doing` with `setting status done requires -s review first`, even with `--human`. On 2026-11-24 the person needed four commands per ticket to close `TASK-655` and `TASK-642` after landing them, and the agent could not do it for them because it looked like self-approval.

`TASK-10135` already lets a person close `backlog`, `to-plan` or `planning` tickets with `-s done --human --summary "<reason>"`. Extend the same rule to `untestable` tickets in `todo` or `doing`. The `--human` history line records who approved it, and the summary records where it landed.

### Change

In `src/chitty/store.py`:

- Add `HUMAN_DONE_UNTESTABLE_STATUSES = frozenset({"todo", "doing"})`.
- Add a keyword argument `untestable: bool` to `direct_done_refusal`. A ticket is `untestable` when its `labels` contain `untestable` (the planning guide sets both label and owner, but the owner changes when someone claims the ticket; every ticket owned by `untestable` today also has the label). A ticket without the label gets the current refusal.
- When `human` and `untestable` and `previous_status` is in `HUMAN_DONE_UNTESTABLE_STATUSES`: return `None` if `has_summary`, else the same `--summary` refusal the planning statuses give, naming `previous_status`.
- When not `human` and `untestable` and `previous_status` is in `HUMAN_DONE_UNTESTABLE_STATUSES`: refuse with a message saying a person closes an `untestable` ticket with `-s done --human --summary "<reason>"`, so an agent can pass the command on.
- Prefer one summary check covering both the planning statuses and this case, with one message template.
- All other cases keep their current results.
- In `Repo._edit_stored`, pass `untestable="untestable" in stored.task.frontmatter.labels`.

In `docs/plan/pipeline-and-feedback.md`, add to the `untestable` bullet that the person closes the ticket with `chitty edit <ID> -s done --human --summary "<reason>"`. The reviewer checks this line; no test covers it.

### Out of scope

- `review → done` for `untestable` tickets (keeps needing a `Reviewed:` note).
- A command that lands a branch (`TASK-10075`).
- Guide wording.

## Acceptance Criteria

- [x] In `tests/test_check_edit.py::TestDirectDoneRefusal::test_direct_done_refusal_matrix`, the Hypothesis property also draws a boolean `untestable` and asserts, without using the module constants: the result is `None` iff `human` and one of (`previous_status == "error"` and `has_note`), (`previous_status` in `{"backlog", "to-plan", "planning"}` and `has_summary`), or (`untestable` and `previous_status` in `{"todo", "doing"}` and `has_summary`); a human `untestable` `todo`/`doing` move without a summary names `--summary` and `previous_status`; a non-human `untestable` `todo`/`doing` move names `--human` and `--summary` and is not `setting status done requires -s review first`; every other case gives the same result as today. Fails without the change.
- [x] In `tests/test_edit_human.py::TestHumanEdit::test_human_direct_done_for_untestable`, for `todo` and `doing`, a ticket labelled `untestable` moves to `done` with `chitty edit <ID> -s done --human --summary "Landed in abc1234."` (exit 0; file has `status: done`, the summary, and `human <status> → done`), while omitting `--human`, omitting `--summary`, or the same ticket without the label exits 1 and leaves the status unchanged. Fails without the change. Regression tests: `tests/test_edit_human.py::TestHumanEdit::test_human_summary_does_not_bypass_review_for_other_statuses`, `tests/test_edit_human.py::TestHumanEdit::test_human_direct_done_from_planning_statuses` and `tests/test_edit_human.py::TestHumanEdit::test_error_to_done_matrix` pass unchanged; `make check` passes.

## Plan

Extend the direct-done decision using the untestable label, first proving the property and CLI tests fail without the change; update the pipeline documentation, run formatting and checks, then hand off for review.

## Notes

### 2026-12-01T21:59:47Z rosy-ebony-puffin

Before the fix, the direct-done property failed on the missing untestable argument and the CLI test failed for both todo and doing with the review-first refusal.

### 2026-12-01T22:10:08Z lively-ochre-puffin

Reviewed: implementation and complete diff match the requested direct closure and documentation.
1: pass - make check passes the property; applying the changed test to the merge base and running pytest test_direct_done_refusal_matrix fails with TypeError: unexpected keyword argument 'untestable'.
2: pass - make check passes the CLI and unchanged regression tests (1525 passed); applying the changed test to the merge base and running pytest test_human_direct_done_for_untestable fails for both todo and doing with 'setting status done requires -s review first'.

## Summary

Human-approved closure now permits labelled untestable tickets in todo or doing with a same-command summary; the refusal directs agents to the human command. Added property and CLI coverage and updated the pipeline plan. make check passed.

## History

- 2026-11-25T22:28:36Z calm-ochre-quail → backlog
- 2026-11-25T22:28:38Z calm-ochre-quail: changed notes
- 2026-11-25T22:34:30Z calm-ochre-quail: changed priority
- 2026-11-25T22:35:12Z calm-ochre-quail: renumbered from TASK-W8FA7M
- 2026-11-30T20:30:15Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:40:57Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:04Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:50:17Z plan-loop: changed owner
- 2026-12-01T16:50:17Z plan-loop to-plan → planning
- 2026-12-01T16:51:16Z plan-loop: replaced notes; changed title, description
- 2026-12-01T16:51:18Z plan-loop: changed acceptance criteria
- 2026-12-01T16:51:18Z plan-loop planning → cold-read
- 2026-12-01T16:52:37Z plan-loop cold-read → planning
- 2026-12-01T16:52:43Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:52:43Z plan-loop planning → to-approve
- 2026-12-01T20:00:01Z human: changed owner
- 2026-12-01T20:00:01Z human to-approve → todo
- 2026-12-01T21:56:45Z rosy-ebony-puffin todo → doing
- 2026-12-01T21:59:11Z rosy-ebony-puffin: wrote the plan
- 2026-12-01T21:59:47Z rosy-ebony-puffin: changed notes
- 2026-12-01T22:02:15Z rosy-ebony-puffin: changed summary
- 2026-12-01T22:04:25Z rosy-ebony-puffin doing → review
- 2026-12-01T22:10:08Z lively-ochre-puffin: changed notes; ticked acceptance criteria
- 2026-12-01T22:10:08Z lively-ochre-puffin review → done
