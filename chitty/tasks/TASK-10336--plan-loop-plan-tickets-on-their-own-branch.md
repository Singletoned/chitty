---
title: 'Plan loop: plan tickets on their own branch'
status: done
created: 2026-12-04
---

## Description

When a worker sends a ticket back to `to-plan` on its own `task-<n>` branch, `scripts/plan_loop.py` skips it (`choose_ticket` returns it in `skipped`, and `run()` prints "plan it in that branch's worktree"). `chitty edit` from `main` refuses such a ticket. So a person must plan it, which defeats the loop.

Plan such tickets in the ticket's own worktree instead. Their planning edits then stay on the ticket branch, which the runner lands with the work, so they need no `chitty land`. Approval from the page already works: `edit_arguments` passes `--human`, which edits the copy in the branch's worktree (`Repo.for_human_edit`).

Changes, all in `scripts/plan_loop.py` and `scripts/plan_loop_prompt.md`:

- `choose_ticket(tickets)` returns the first unowned ticket, with or without a `branch` field (from `chitty list --json`). Drop the skipped list and its message.
- `worktree_arguments(task_id, on_branch)` returns `["worktree", "task", task_id]` when `on_branch` is true, and the current `plan` arguments otherwise. `run()` passes whether the ticket has a `branch`. `resume` and `resume_answered` (through `restore_cwd`) take it from the record's saved `cwd`: a branch ticket's worktree directory name does not start with `plan-loop-`.
- In `run()`, for a branch ticket: create the worktree first, then claim it (`-s planning --owner plan-loop`) with the worktree as working directory. For the "left nothing" check, compare commits against the worktree's `HEAD` recorded before the session, not `main..HEAD` (the ticket branch already has commits). On a failed session that left nothing, set the ticket back to `to-plan` there and keep the worktree and branch. A rebase conflict while `chitty worktree task` prepares the worktree fails the run loudly; leave it to a person. Main-branch tickets behave as now.
- Move the prompt building out of `run()` into `build_prompt(task_id, session, worktree, record, on_branch) -> str`. The prompt's `ready` outcome takes a `{land}` placeholder: "and land the plan branch with `chitty land`" for a plan branch, and "and do not run `chitty land`: the edits stay on the ticket's branch" for a ticket branch.

Out of scope: the review page; tickets owned by someone else.

## Acceptance Criteria

- [ ] Update `tests/test_plan_loop.py::test_choose_ticket`: over the same generated tickets, `choose_ticket` returns the first ticket with no owner, whether or not it has a `branch`, or `None`; drop the assertion about the skipped list.
- [ ] Update `tests/test_plan_loop.py::test_worktree_arguments` to take a generated `on_branch` too: it returns `["worktree", "task", task_id]` when `on_branch` is true and `["worktree", "plan", "loop-" + task_id.lower()]` otherwise.
- [ ] New test `tests/test_plan_loop.py::test_prompt_land_step`: `build_prompt(..., on_branch=True)` tells the agent not to run `chitty land`, and `build_prompt(..., on_branch=False)` tells it to run `chitty land`.

## Plan

Update selection and worktree restoration for ticket branches, track the pre-session commit for cleanup, and extract branch-aware prompt construction. Add focused property and workflow tests, verify failures before the fix, then run formatting and checks.

## Notes

### 2026-12-05T03:04:28Z brisk-navy-zander

Before the fix, the four focused selection, worktree arguments, restoration and prompt tests failed; all pass after the change.

### 2026-12-05T03:12:04Z honest-ochre-kestrel

Reviewed: selection, worktree restoration and branch-aware prompt changes verified.
1: pass - test_choose_ticket passes; on merge-base it fails with (None, []) != None.
2: pass - test_worktree_arguments passes; on merge-base it fails with TypeError for the extra argument.
3: pass - test_prompt_land_step passes; on merge-base it fails with AttributeError for build_prompt.
Evidence: pytest tests/test_plan_loop.py -q: 22 passed; make check passed. The three tests were also run against the merge-base with the branch test changes applied.

### 2026-12-05T04:12:14Z honest-ochre-kestrel

Runner error (landing): landing check timed out after 3600 seconds; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10336`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10336-20261205030829109629Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-05T09:02:21Z human

Landing retry, 2026-12-05, with the person's agreement: the landing check timed out because OrbStack's VM was suspended while the Mac was in DarkWake, not because of this branch. Docker answers again; set back to `done` so the runner retries landing without another review.

### 2026-12-05T23:49:01Z golden-navy-kestrel

2026-12-05 plan-loop trial: at 23:45:04 UTC, `chitty run --loop --mode plan` stopped with exit 1 (Sump event `7acfe9895347427d9df66bdcdd926425`). Terminal output showed that `chitty worktree task TASK-10185` stopped on a rebase conflict in `.worktrees/task-10185`, before the planner claimed the ticket. `git status` shows the only conflict is in the ticket file itself. This is the stop for manual resolution specified here and in `TASK-10327`, not the earlier missing-worktree failure. Resolve the rebase in that worktree before restarting the plan loop; triage left it untouched.

### 2026-12-06T01:16:44Z nimble-amber-vole

2026-12-06 plan-loop trial: at 01:12:52 UTC, `chitty run --loop --mode plan` stopped with exit 1 (Sump event `89f99fd1d20045a6b0ae640b9b65391b`). The terminal shows `chitty worktree task TASK-10324` stopped on a rebase conflict before the planner claimed “Remove `chitty run --check-setup`”. Git shows an unresolved conflict in `src/chitty/cli.py` in `.worktrees/task-10324`; unlike the earlier `TASK-10185` incident, this is not a ticket-file conflict. This is the manual-resolution stop specified here and in `TASK-10327`. The inbox suggestion “Plan loop: one unpreparable ticket stops the whole loop” (`c6e1e36ac3b940a4a599dbd5bbeac3df`) already tracks changing that policy. Triage left the rebase untouched.

## Summary

The planning loop now selects returned tickets and plans them in their existing task worktrees, preserving the branch on an empty failed session. Resumes restore the correct worktree type, and prompts distinguish task branches from plan branches. Verified with make check and make test (1623 passed).

## History

- 2026-12-04T20:05:30Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:30Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:20Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:14:11Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:14:14Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:14:17Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:14:20Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:14:23Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:14:23Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:16:00Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T21:16:00Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:16:04Z sunny-fawn-kestrel planning → todo
- 2026-12-05T02:57:09Z brisk-navy-zander todo → doing
- 2026-12-05T03:00:12Z brisk-navy-zander: wrote the plan
- 2026-12-05T03:04:28Z brisk-navy-zander: changed notes, summary
- 2026-12-05T03:07:20Z brisk-navy-zander: changed owner
- 2026-12-05T03:07:20Z brisk-navy-zander doing → review
- 2026-12-05T03:12:04Z honest-ochre-kestrel: changed notes
- 2026-12-05T03:12:04Z honest-ochre-kestrel review → done
- 2026-12-05T04:12:14Z honest-ochre-kestrel: changed notes
- 2026-12-05T04:12:14Z honest-ochre-kestrel done → error
- 2026-12-05T09:02:21Z human: changed notes
- 2026-12-05T09:02:21Z human error → done
- 2026-12-05T23:49:01Z golden-navy-kestrel: changed notes
- 2026-12-06T01:16:44Z nimble-amber-vole: changed notes
