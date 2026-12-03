---
title: "`chitty land` lands a passed ticket branch with code"
status: todo
labels:
  - epic:TASK-10260
created: 2026-11-27
---

## Description

A reviewer started by hand has no command to land a passed ticket. The guide (`src/chitty/guide-runner.md`, copied into each repository's `AGENTS.md` block) tells them to rebase, run the checks and fast-forward `main` by hand. On 2026-11-26 a fast-forward failed unnoticed when `main` moved, and two tickets landed with provisional IDs.

The runner already does all of this in `_land` / `_land_locked` (`src/chitty/run.py`): rebase, bookkeeping squash, config and protected-path guards, setup, landing check, renumber, fast-forward, retry when `main` moves, then remove the worktree and branch. `chitty land` (`src/chitty/land.py`) today lands only ticket-only `plan/` and `task-` branches, and refuses a `task-` branch that changes any other file (`changes outside TASK-<n>`).

Change: add `land_branch(repo: Repo) -> str` to `src/chitty/run.py` (`run.py` already imports `land.py`, so this avoids an import cycle) and have `chitty land` in `cli.py` call it instead of `land.land`. `land_branch`:

- On a `task-<n>` branch that changes any non-ticket file (a path in `git.changed_paths(root, main, "HEAD")` for which `is_ticket_path` is false, checked before taking any lock), lands it with `_land`, passing `Repo.open(git.main_checkout(root))`, the current worktree path, `NextAction("review", <id>)`, and the same setup and `landing_command(check, landing_check)` that `_land_pending` uses. It returns `TASK-<n>`.
  Before calling `_land` it reads the ticket's status and the `setup` and `check` settings from that main-checkout `Repo`, and refuses if they are wrong. It raises `ChittyError` if `_land` returns `False`. `_land` and `_land_pending` stay unchanged.
- Otherwise calls `land.land(repo)` as today (ticket-only `plan/` and `task-` branches) and returns its commit.

`cli.land` prints `landed <returned value>`; `land_branch` prints nothing. On the new path it refuses, exiting non-zero with `main` unchanged:

- when the ticket is not `done`, naming its status;
- when `setup` or `check` is not configured, naming the missing setting;
- on any error `_land` raises.

Like the runner, it removes the worktree and branch on success.

Also change the hand-reviewer sentence in `src/chitty/guide-runner.md` to say a reviewer started by hand whose review passed sets the ticket `done` and runs `chitty land` in its worktree. Do not edit `AGENTS.md` on the branch; `chitty init` on main refreshes it.

Update the `non-ticket` case of `tests/test_land.py::test_task_land_guards`: its ticket is `to-plan`, so it now fails on status, not on `other.txt`. Its `other-ticket` case is unchanged: a file under `chitty/` is a ticket path, so `land.land` still refuses it.

No property test: this wires an existing, tested routine to a command; the cases are a small fixed set.

Out of scope: landing from the main checkout by ID; recovering `error` tickets (TASK-10265); `plan/` branches.

## Acceptance Criteria

- [ ] New test `tests/test_land.py::test_land_done_task_branch_with_code_change`: in the `landing` fixture, with the ticket `done` and a committed non-ticket file on the branch, `chitty land` run in the worktree exits 0, prints `landed TASK-1`, `main` contains the file, and the branch and worktree are gone.
- [ ] New test `tests/test_land.py::test_land_task_branch_with_code_change_refuses`, with subtests: the same branch with the ticket in `review`, and with the ticket `done` but `setup` removed from `chitty.toml` in a commit on `main`. Each makes `chitty land` exit non-zero with output naming `review` or `setup`, and leaves `main` at its commit from before the call.
- [ ] Regression tests: `.venv/bin/pytest tests/test_land.py tests/test_landing.py tests/test_landing_retry.py` passes, with the `non-ticket` case of `test_task_land_guards` updated.

## History

- 2026-11-27T08:49:14Z mellow-amber-wren → backlog
- 2026-11-27T08:49:15Z mellow-amber-wren: changed notes
- 2026-11-30T20:30:18Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:03Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:23Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T17:14:28Z kind-ebony-gannet: changed labels
- 2026-12-03T10:43:57Z plan-loop: changed owner
- 2026-12-03T10:43:57Z plan-loop to-plan → planning
- 2026-12-03T10:45:15Z plan-loop: replaced notes; changed title, labels, description, acceptance criteria
- 2026-12-03T10:45:15Z plan-loop planning → cold-read
- 2026-12-03T10:46:19Z plan-loop: changed description, acceptance criteria
- 2026-12-03T10:46:19Z plan-loop cold-read → planning
- 2026-12-03T10:46:27Z plan-loop: changed acceptance criteria
- 2026-12-03T10:46:27Z plan-loop planning → cold-read
- 2026-12-03T10:47:29Z plan-loop: changed description, acceptance criteria
- 2026-12-03T10:47:29Z plan-loop cold-read → planning
- 2026-12-03T10:47:32Z plan-loop planning → to-approve
- 2026-12-03T10:47:40Z plan-loop: changed description
- 2026-12-03T11:42:30Z human: changed owner
- 2026-12-03T11:42:30Z human to-approve → todo
