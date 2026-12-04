---
title: 'Plan loop: plan tickets on their own branch'
status: todo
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
