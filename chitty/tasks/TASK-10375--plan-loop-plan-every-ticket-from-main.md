---
title: 'Plan loop: plan every ticket from `main`'
status: done
labels:
  - epic:plan-loop
priority: high
difficulty: low
depends_on:
  - TASK-10374
created: 2026-12-06
moved_from: TASK-GWQZJX
---

## Description

`run_plan` in `src/chitty/planning.py` plans a `to-plan` ticket that has its own branch in that branch's worktree (`on_branch`, from TASK-10336), so planning edits and split-off tickets stay on the branch. Decided with the person on 2026-12-06: plan every ticket from `main`. Once a return to `to-plan` ends the ticket's branch (TASK-10374), no `to-plan` ticket should have one.

In `src/chitty/planning.py`:

- `choose_ticket` also skips a ticket whose `chitty list --json` entry has a `branch`; `run_plan` prints `skipped <ID>: has branch <branch>` to stderr for each one skipped.
- Remove every branch-ticket path: `on_branch` throughout `run_plan` (claim, worktree creation, the blocked edit, the clean-failure edit), `ticket_edit_worktree` (with its rebase abort), `worktree_arguments` (inline the `plan loop-<id>` arguments), the `on_branch` parameter of `build_prompt` (the `{land}` text is always the plan-branch one), and the `task` case in `restore_cwd`, `create_worktree` and the `join_session` and `resume_answered` callbacks.
- `restore_cwd`: a missing `cwd` whose name does not start `plan-loop-` raises `ValueError("Cannot restore cwd: <cwd> is not a plan-loop worktree")` without creating anything.
- Keep blocking a ticket whose plan worktree cannot be prepared (TASK-10369): the `Plan loop could not prepare the worktree:` note and `blocked` edit, from the main checkout.

`chitty worktree task` in `src/chitty/run.py` is unchanged.

## Acceptance Criteria

- [ ] A new test in `tests/test_planning.py`, `test_run_plan_skips_branch_ticket`, using the setup of `test_run_plan_starts_and_resumes`: TASK-1 is `to-plan` and committed on branch `task-1` (as in the existing `test_run_plan_blocks_unpreparable_ticket`), and TASK-2 is `to-plan` on `main`. `chitty run --mode plan` plans TASK-2, its stderr contains `skipped TASK-1: has branch task-1`, and TASK-1 is unchanged.
- [ ] Existing tests in `tests/test_planning.py` follow the removal: `test_restore_cwd` loses its `on_branch` parameter, and a separate plain test, `test_restore_cwd_refuses_task_worktree`, passes a missing `cwd` of `<tmp>/task-1` and asserts `ValueError` matching `is not a plan-loop worktree` with no create call; `test_choose_ticket` covers the `branch` skip; `test_worktree_arguments` and `test_run_plan_blocks_branch_when_worktree_cannot_be_created` are deleted; `test_prompt_land_step` calls `build_prompt` without the flag; `test_run_plan_blocks_unpreparable_ticket` is rewritten for a ticket on `main` whose `chitty worktree plan` fails because a plain file exists at `.worktrees/plan-loop-task-1`, asserting `blocked`, no owner, and a note starting `Plan loop could not prepare the worktree:` and containing `already exists`. (Git leaves the `plan/loop-task-1` branch behind in that case; out of scope.)

## Plan

Skip and report branch tickets; simplify planning and session restoration to plan worktrees only, retaining main-checkout failure blocking. Update focused unit and integration tests, verify failure before fix, then run formatting and checks.

## Notes

### 2026-12-06T11:27:49Z sunny-teal-wren

Before the fix, the branch-selection property test failed on a ticket with a branch, and the missing task-worktree restoration test failed instead of refusing creation. Both pass after the change.

### 2026-12-06T11:33:44Z calm-silver-falcon

Reviewed: Checks and focused planning tests pass.
1: pass - test_run_plan_skips_branch_ticket passes; on merge-base with branch tests it fails because stderr lacks the skip message.
2: pass - make check and pytest tests/test_planning.py -q (51 passed). On merge-base with branch tests, choose_ticket fails for a branch, restore_cwd_refuses_task_worktree fails with TypeError, and updated restore and prompt tests fail on old signatures; the rewritten worktree-obstruction test passes on existing behavior.

## Summary

Planning now skips and reports branch tickets, uses only plan worktrees, and blocks preparation failures from main. Updated integration and property tests; make check and make test pass.

## History

- 2026-12-06T11:01:18Z witty-silver-jay → cold-read
- 2026-12-06T11:02:24Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T11:03:10Z witty-silver-jay: changed acceptance criteria
- 2026-12-06T11:05:54Z witty-silver-jay cold-read → todo
- 2026-12-06T11:05:57Z witty-silver-jay: renumbered from TASK-GWQZJX
- 2026-12-06T11:21:48Z sunny-teal-wren todo → doing
- 2026-12-06T11:23:59Z sunny-teal-wren: wrote the plan
- 2026-12-06T11:27:49Z sunny-teal-wren: changed notes, summary
- 2026-12-06T11:29:46Z sunny-teal-wren: changed owner
- 2026-12-06T11:29:46Z sunny-teal-wren doing → review
- 2026-12-06T11:33:44Z calm-silver-falcon: changed notes
- 2026-12-06T11:33:44Z calm-silver-falcon review → done
