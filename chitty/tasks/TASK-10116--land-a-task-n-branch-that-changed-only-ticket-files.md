---
title: Land a `task-<n>` branch that changed only ticket files
status: planning
labels:
  - bug
created: 2026-11-28
---

## Description

When a ticket's status changes on its `task-<n>` branch but the branch has no code, nothing lands it: the runner lands only after a passed review. Evidence:

- In echonomicon a worker returned `TASK-N82DP6` to `to-plan` on `task-n82dp6`. A planner then ran `chitty edit TASK-N82DP6 -s planning` in the main checkout, as `chitty guide plan` says, and Chitty refused: "latest committed version is on branch task-n82dp6".
- In chitty, `TASK-551` was returned to planning on `task-551`, then superseded and archived there. `main` kept showing it as `todo` for six days, until a setup upgrade edited `main`'s copy and the ticket became "changed on both".

Change:

- `land` (`src/chitty/land.py`) also accepts the ticket's own `task-<n>` branch (`Repo.own_ticket_branch`), not only `plan/` branches. Its existing check that every changed path is a ticket file stays the guard.
- In `_run_ticket_with_log` (`src/chitty/run.py`), right after `_agent_sessions` returns for a work session (not review, not repair), when the ticket's new status is `to-plan`, `blocked` or `dropped` and `_branch_has_work(worktree, main_branch)` is false, call `land` on the worktree's repo inside `locks.landing_lock(main_repo.root)`, as `_land` does. If it raises `ChittyError` (including a dirty worktree or main checkout), print `not landed <id>: <error>` on stderr and carry on; the ticket stays as it is on its branch.

Out of scope: removing the branch or worktree (they now match `main`; a later claim reuses them), branches with code (they still go through review), and guide wording.

## Acceptance Criteria

- [ ] In `tests/test_land.py`: in a `task-1` worktree whose branch only moved `TASK-1` to `to-plan` with a note, `chitty land` puts that change on `main` as one commit, after which `chitty edit TASK-1 -s planning` in the main checkout succeeds. On a `task-1` branch that also changed a non-ticket file, `chitty land` exits non-zero with `not a ticket file` and `main` is unchanged.
- [ ] New `tests/test_run_lands_ticket_only_branch.py`, with a fake agent built as in `tests/test_run_claims_on_branch.py` that runs `chitty edit TASK-1 -s to-plan --note "Needs a decision."` and commits nothing else: after `chitty run`, `main`'s copy of `TASK-1` (`git show main:<path>`) is `to-plan` with the note. When the fake agent also commits a non-ticket file, `main`'s copy is unchanged.
- [ ] Regression tests: `tests/test_land.py`, `tests/test_landing.py` and `tests/test_run_claims_on_branch.py` pass.

## Notes

Back to planning 2026-11-28: the person thinks landing a ticket-only branch without review is risky (the agent may have damaged the ticket). Replan once that is settled.

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:07Z mellow-pearl-adder: changed notes
- 2026-11-28T20:05:50Z mellow-pearl-adder backlog → planning
- 2026-11-28T20:05:53Z mellow-pearl-adder: replaced notes; changed title, labels, description, acceptance criteria
- 2026-11-28T20:06:02Z mellow-pearl-adder planning → cold-read
- 2026-11-28T20:06:53Z mellow-pearl-adder cold-read → planning
- 2026-11-28T20:06:55Z mellow-pearl-adder: changed description
- 2026-11-28T20:06:55Z mellow-pearl-adder planning → todo
- 2026-11-28T20:22:36Z mellow-pearl-adder: changed notes
- 2026-11-28T20:22:36Z mellow-pearl-adder todo → to-plan
- 2026-11-28T21:18:52Z mellow-pearl-adder to-plan → planning
