---
title: 'Plan loop: plan every ticket from `main`'
status: todo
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

## History

- 2026-12-06T11:01:18Z witty-silver-jay → cold-read
- 2026-12-06T11:02:24Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-06T11:03:10Z witty-silver-jay: changed acceptance criteria
- 2026-12-06T11:05:54Z witty-silver-jay cold-read → todo
- 2026-12-06T11:05:57Z witty-silver-jay: renumbered from TASK-GWQZJX
