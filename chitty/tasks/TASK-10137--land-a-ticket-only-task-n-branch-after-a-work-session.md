---
title: Land a ticket-only `task-<n>` branch after a work session
status: done
labels:
  - bug
depends_on:
  - TASK-10116
created: 2026-11-28
moved_from: TASK-KCFFG4
---

## Description

Follow-up to `TASK-10116`, which lets `land` (`src/chitty/land.py`) land a `task-<n>` branch that changed only its own ticket. This makes the runner use it, so a worker who returns a ticket to `to-plan`, blocks it or drops it without code puts that change on `main` at once.

Change: in `_run_ticket_with_log` (`src/chitty/run.py`), right after `_agent_sessions` returns for a work session (not review, not repair), when the ticket's new status is `to-plan`, `blocked` or `dropped` and `_branch_has_work(worktree, main_branch)` is false, call `land` on the worktree's repo inside `locks.landing_lock(main_repo.root)`, as `_land` does. If it raises `ChittyError` (including a dirty worktree, a dirty main checkout or a failed guard), print `not landed <id>: <error>` on stderr and carry on; the ticket stays as it is on its branch.

Out of scope: removing the branch or worktree (they now match `main`; a later claim reuses them).

## Acceptance Criteria

- [x] New `tests/test_run_lands_ticket_only_branch.py`, with a fake agent built as in `tests/test_run_claims_on_branch.py` that runs `chitty edit TASK-1 -s to-plan --note "Needs a decision."` and commits nothing else: after `chitty run`, `main`'s copy of `TASK-1` (`git show main:<path>`) is `to-plan` with the note. When the fake agent also commits a non-ticket file, `main`'s copy is unchanged. Fails today.

## Plan

Add runner integration tests for a ticket-only return and a branch with code, verify the first fails, then land eligible work-session branches under the landing lock and report landing errors without interrupting the runner.

## Notes

Before the fix, the new ticket-only integration test failed because main remained todo; the code-change case passed.

Decided: an agent that removed its worktree skips ticket-only landing, because there is no worktree to land and existing runner behavior reports the branch status. A dirty main checkout can make land squash the ticket branch before reporting failure; the ticket status remains on the branch.

Reviewed: Ticket-only work-session outcomes land as intended.
1: pass - `make check` passed (1428 tests); on the merge base, `PYTHONPATH=<base>/src:<base> python -m pytest tests/test_run_lands_ticket_only_branch.py -q` failed the ticket-only test with main still `todo`, while the code-change case passed. The dirty-worktree test also failed before the fix as expected.

## Summary

Runner lands ticket-only work-session returns to planning, blocked or dropped under the landing lock; landing failures are reported without changing the outcome. Integration tests cover successful landing, code changes and dirty worktrees; make check passes.

## History

- 2026-11-28T21:23:09Z mellow-pearl-adder → todo
- 2026-11-28T21:23:11Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T21:23:22Z mellow-pearl-adder: renumbered from TASK-KCFFG4
- 2026-11-28T22:39:49Z able-umber-raven todo → doing
- 2026-11-28T22:41:54Z able-umber-raven: wrote the plan
- 2026-11-28T22:42:25Z able-umber-raven: changed notes
- 2026-11-28T22:44:56Z able-umber-raven: changed notes
- 2026-11-28T22:46:57Z able-umber-raven: changed summary
- 2026-11-28T22:48:55Z able-umber-raven doing → review
- 2026-11-28T22:54:19Z zesty-violet-vole: changed notes; ticked acceptance criteria
- 2026-11-28T22:54:19Z zesty-violet-vole review → done
