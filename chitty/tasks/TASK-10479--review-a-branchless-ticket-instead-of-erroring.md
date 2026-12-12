---
title: Review a branchless ticket instead of erroring
status: done
priority: medium
created: 2026-12-12
moved_from: TASK-M58K7B
---

## Description

Some tickets are worked in the main checkout with no ticket branch, such as operations tickets where an agent runs commands with the owner. When such a ticket reaches `review`, `chitty run --mode review` sets it to `error` with "has no branch `task-N` and no worktree" (`_run_ticket_with_log` in `src/chitty/run.py`). A person must then force it to `done`, and the work gets no independent review. Seen in plinth on 2026-12-11.

Change: when a review ticket has no local branch and no worktree, the runner creates the branch from `main`, as work mode already does in `_worktree`, and reviews it as usual. The reviewer sees no code diff and judges the ticket on its notes and live evidence. Landing then carries only the ticket edits.

- Remove the missing-branch `error` path in `_run_ticket_with_log` and the `raise ChittyError(f"review ticket {action.id} has no branch {branch}")` branch in `_worktree`.
- Remove the missing-branch bullet from `src/chitty/roles/repair.md`, since that error can no longer happen.
- In `src/chitty/roles/review.md`, say in one short line that when the branch has no changes besides the ticket file, the reviewer judges the ticket against its notes and the evidence available. The removed repair bullet makes room.
- Update rule 1 of the review preparation list in `docs/plan/next-action-and-runner.md`.

Out of scope: a `branchless` ticket field, and a warning on `chitty edit -s review`. Neither is needed once the runner handles the case. A ticket whose branch was deleted after real work will now be reviewed against `main`; the reviewer fails it back to `doing` if its criteria are not met. Closing grouping tickets as `done` is TASK-10478.

This replaces TASK-10302, which edits the same missing-branch path to name landed work in the error note. Its cases (work already on `main`) are reviewed directly here. Approve one of the two, not both.

No property test: one fixed scenario driven by real Git and the runner.

## Acceptance Criteria

- [x] Replace `tests/test_review_merge.py::test_missing_review_branch_errors_and_is_selected_for_repair` with `tests/test_review_merge.py::test_branchless_review_ticket_is_reviewed_and_landed`: with a ticket set to `review` on `main` and no `task-1` branch or worktree, `chitty run --mode review` prints `TASK-1: review → done`, launches the reviewer agent, and leaves `main` holding the ticket as `done` with no `task-1` branch.
- [x] `make check` and `make test` pass.

## Plan

Replace the missing-branch regression with an end-to-end review and landing test, verify it fails, then reuse normal branch creation for review and update the review and repair guidance. Run formatting, checks and tests.

## Notes

### 2026-12-12T18:50:00Z able-jade-kestrel

Before the fix, the new branchless review test failed: expected review → done, got review → error.

### 2026-12-12T18:55:36Z able-jade-kestrel

The first full test run exposed two obsolete missing-branch expectations; updated them and added coverage for manual review worktree creation. The full suite then passed.

### 2026-12-12T19:03:47Z upbeat-violet-eel

Reviewed: branchless reviews create and land a ticket branch.
1: pass - `make test` passes the end-to-end and manual worktree tests; on the merge base those tests fail respectively with `review → error` and `review ticket TASK-1 has no branch task-1`.
2: pass - `make check` passes; `make test` passes (1990 tests, 759 subtests).

## Summary

Branchless review tickets now get a branch from main, run the reviewer and land normally. Updated reviewer guidance and runner documentation. The new end-to-end test failed before the fix and passes afterward; make check and make test pass.

## History

- 2026-12-12T11:17:56Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:57Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:16Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:16Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-M58K7B
- 2026-12-12T11:44:30Z plan-loop: changed owner
- 2026-12-12T11:44:30Z plan-loop to-plan → planning
- 2026-12-12T11:45:52Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T11:45:53Z plan-loop: replaced notes
- 2026-12-12T11:45:58Z plan-loop planning → cold-read
- 2026-12-12T11:46:23Z plan-loop: cold read
- 2026-12-12T11:46:24Z plan-loop cold-read → planning
- 2026-12-12T11:46:30Z plan-loop: changed description
- 2026-12-12T11:46:34Z plan-loop planning → to-approve
- 2026-12-12T11:46:50Z plan-loop: changed description
- 2026-12-12T12:52:12Z human to-approve → todo
- 2026-12-12T17:05:52Z lively-bronze-quail: changed owner
- 2026-12-12T18:46:46Z able-jade-kestrel todo → doing
- 2026-12-12T18:49:22Z able-jade-kestrel: ran work with agent_command
- 2026-12-12T18:49:33Z able-jade-kestrel: wrote the plan
- 2026-12-12T18:50:00Z able-jade-kestrel: changed notes
- 2026-12-12T18:55:36Z able-jade-kestrel: changed notes, summary
- 2026-12-12T18:57:38Z able-jade-kestrel: changed owner
- 2026-12-12T18:57:38Z able-jade-kestrel doing → review
- 2026-12-12T19:00:55Z upbeat-violet-eel: ran review with agent_command
- 2026-12-12T19:03:47Z upbeat-violet-eel: changed notes; ticked acceptance criteria
- 2026-12-12T19:03:47Z upbeat-violet-eel review → done
