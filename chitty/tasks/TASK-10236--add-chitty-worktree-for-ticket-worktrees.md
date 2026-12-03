---
title: Add `chitty worktree` for ticket worktrees
status: todo
labels:
  - epic:TASK-10260
created: 2026-12-02
---

## Description

An agent or person who starts a ticket by hand has no command to make its worktree. They guess the branch and directory names, and skip `setup`. The runner does all this in `_worktree` and `_setup` (`src/chitty/run.py`).

The person decided (2026-12-02): one command creates every worktree, a parameter chooses the kind, it uses the runner's place and naming, and it runs the configured `setup`. This ticket adds the command with the `task` kind. `TASK-10282` adds `plan` and `hotfix`.

Add `chitty worktree task <ID>`. The kind is a `click.Choice` argument. It makes or reuses branch `task-12` in the main checkout's `.worktrees/task-12`, from any checkout of the repository.

Add `create_worktree(repo: Repo, kind: Literal["task"], name: str) -> Path` to `src/chitty/run.py`. It:

- opens the main checkout's `Repo` (`git.main_checkout`), uses its config, and calls `git.prune_worktrees`;
- resolves the ID and refuses a `done`, `dropped` or archived ticket, naming which;
- holds `locks.run_lock`, with the `NextAction`'s mode, until setup ends, so it refuses while a run holds the ticket;
- calls `_worktree` with a `NextAction`, mode `review` if the ticket's status is `review`, else `work`, so it reuses an existing branch or worktree as the runner does;
- runs `_setup` there with `command_timeout`, or skips it if `setup` is not set.

`cli.py` prints only the absolute path on stdout, so `cd "$(chitty worktree task 12)"` works. Every refusal exits non-zero. If setup fails, the command keeps the worktree, exits non-zero, and prints `_setup`'s message and the worktree's path on stderr. An interrupt during setup (`RunInterrupted`) exits 130, as in `chitty run`.

Describe the command in `README.md` beside the `setup` setting, and in `docs/plan/cli.md`.

Out of scope: changing ticket status or owner; rebasing an existing worktree; removing worktrees; MCP; the guides.

## Acceptance Criteria

- [ ] Test `tests/test_worktree_command.py::test_task_creates_and_sets_up`: run from the main checkout and from a linked worktree, the command exits 0, stdout is only the absolute path of the main checkout's `.worktrees/task-1`, branch `task-1` is at `main`, and a file the `setup` command writes is there. With `setup` unset it also exits 0. (Fixed cases around Git processes, so no property; likewise below.)
- [ ] Test `tests/test_worktree_command.py::test_task_reuses_branch_and_worktree`: for a ticket with a `task-1` branch holding a commit, the command succeeds both with no worktree and, run again, with one. Both print the same path, keep the branch's commit, and run `setup`.
- [ ] Test `tests/test_worktree_command.py::test_task_refuses`, with a case each for a `done`, a `dropped`, an archived and an unknown ticket, a `review` ticket with no branch, and a ticket whose run lock is held. Each exits non-zero, names the cause, and leaves the branches and `git worktree list` unchanged.
- [ ] Test `tests/test_worktree_command.py::test_setup_failure_keeps_worktree`: with a failing `setup`, the command exits non-zero, prints the path and the setup exit status on stderr and nothing on stdout, and the worktree remains.

## History

- 2026-12-02T15:48:27Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:28Z kind-ebony-gannet: changed notes
- 2026-12-02T17:14:06Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T17:14:23Z kind-ebony-gannet: changed labels
- 2026-12-02T21:33:38Z upbeat-coral-stoat: changed notes
- 2026-12-03T13:04:47Z plan-loop: changed owner
- 2026-12-03T13:04:47Z plan-loop to-plan → planning
- 2026-12-03T13:06:28Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T13:06:34Z plan-loop planning → cold-read
- 2026-12-03T13:06:59Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T13:06:59Z plan-loop cold-read → planning
- 2026-12-03T13:07:06Z plan-loop planning → cold-read
- 2026-12-03T13:08:22Z plan-loop: changed description
- 2026-12-03T13:08:22Z plan-loop cold-read → planning
- 2026-12-03T13:08:33Z plan-loop: changed owner
- 2026-12-03T13:08:33Z plan-loop planning → to-approve
- 2026-12-03T14:25:37Z human: changed owner
- 2026-12-03T14:25:37Z human to-approve → todo
