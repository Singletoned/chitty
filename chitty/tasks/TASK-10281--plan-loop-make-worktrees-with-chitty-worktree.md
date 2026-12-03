---
title: "Plan loop: make worktrees with `chitty worktree`"
status: todo
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10282
  - TASK-10284
created: 2026-12-03
moved_from: TASK-M2RBN5
---

## Description

`run` in `scripts/plan_loop.py` makes each planning worktree with `git worktree add` and no setup, so `.venv/bin/chitty` is missing there and cold readers fail (exit 127).

Replace that call with `chitty worktree plan loop-<lower-case ID>` (using the script's `chitty` variable) and use the path, the only thing it prints on stdout. Strip the newline. Let its stderr through: `command(..., capture=True)` hides it, so make the helper capture only stdout. Branch and directory keep today's names: `plan/loop-task-1` and `.worktrees/plan-loop-task-1`. If the command fails, the script raises as it does today when `git worktree add` fails, leaving the ticket claimed.

Today, when a session fails, `run` removes the worktree only if `git status --porcelain --ignored` is empty (and there is no record or commit). Setup leaves ignored files (such as `.venv/` and `.chitty/`), so instead compare that output with what it printed just after the worktree was made, before the session starts. Add two pure functions and use them in `run`:

- `worktree_arguments(task_id)`: the list of arguments after `chitty`.
- `session_left_nothing(record_exists, status_before, status_after, commits)`: the `clean` value `TASK-10284` passes to `failure_message`. True when there is no record, the two status outputs are equal and `commits` (the `git rev-list` output, a string) is `""`.

`git worktree remove` already removes ignored files.

As the person decided for this file (`TASK-10284`), tests start no process and use no Git. So no test runs the real command from `run`.

Out of scope: the cold-reader agent file (`TASK-10267`); resuming sessions; what happens to a claimed ticket when setup fails.

## Acceptance Criteria

- [ ] In `tests/test_plan_loop.py`: property tests `test_worktree_arguments` (vary the ticket ID: the result is `worktree`, `plan` and `loop-` plus the lower-case ID) and `test_session_left_nothing` (vary all four inputs: true exactly when there is no record, the statuses match and there are no commits). Each fails when the function it tests returns `None`.
- [ ] `git grep -nE '"worktree", "add"' scripts/plan_loop.py` prints nothing, and `.venv/bin/pytest -q tests/test_plan_loop.py` passes.

## History

- 2026-12-03T13:06:30Z plan-loop → planning
- 2026-12-03T13:07:01Z plan-loop: changed dependencies
- 2026-12-03T13:07:11Z plan-loop planning → cold-read
- 2026-12-03T13:08:29Z plan-loop: changed description, acceptance criteria
- 2026-12-03T13:08:29Z plan-loop cold-read → planning
- 2026-12-03T13:08:41Z plan-loop: changed owner
- 2026-12-03T13:08:41Z plan-loop planning → to-approve
- 2026-12-03T13:08:48Z plan-loop: renumbered from TASK-M2RBN5
- 2026-12-03T15:37:33Z plan-loop: changed owner, dependencies, description, acceptance criteria
- 2026-12-03T15:37:33Z plan-loop to-approve → planning
- 2026-12-03T15:37:36Z plan-loop planning → cold-read
- 2026-12-03T15:39:07Z plan-loop: changed description
- 2026-12-03T15:39:07Z plan-loop cold-read → planning
- 2026-12-03T15:39:11Z plan-loop: changed owner
- 2026-12-03T15:39:11Z plan-loop planning → to-approve
- 2026-12-03T19:30:41Z human: changed owner
- 2026-12-03T19:30:41Z human to-approve → todo
