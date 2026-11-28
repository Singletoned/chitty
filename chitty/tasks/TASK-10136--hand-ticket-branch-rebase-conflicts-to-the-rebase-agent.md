---
title: Hand ticket-branch rebase conflicts to the rebase agent
status: dropped
labels:
  - bug
depends_on:
  - TASK-10130
created: 2026-11-28
moved_from: TASK-THPCTW
---

## Description

Follow-up to `TASK-10130` (decided with the person, 2026-11-28: the runner rebases a ticket branch whose ticket changed on both it and `main`, and resolves the conflicts). After `TASK-10130`, `_rebase_conflicted_branches` in `src/chitty/run.py` aborts and reports a rebase that conflicts. This ticket must get those conflicts, in ticket files or code, resolved by a rebase agent.

Plan it only after `TASK-10130` lands. A cold read on 2026-11-28 found the first design (call an agent from `_rebase_conflicted_branches`) unworkable as written:

- The agent needs `agent`, `project`, `environment` and `log`, which exist only inside a ticket run (`_run_ticket_with_log`), not in `run`'s housekeeping.
- `_rebase_conflicted_branches` runs under the landing lock, so a long agent session would stall landing.
- `_prepare_review`'s rebase-agent path writes `Review failed (integration)` and builds messages from the conflict paths; extracting it needs a stated signature.

A likely simpler design to check first: stop skipping such a ticket in selection when its plain rebase fails, and let the existing work and review steps resolve it. Review preparation already starts a rebase agent (`_prepare_review`), and `_rebase_work_worktree` already hands code conflicts to the worker but refuses ticket-file conflicts. The open question is how the run reads a ticket whose `source_of` raises "changed on both".

## Acceptance Criteria

- [ ] In `tests/test_run_rebases_conflicted_branches.py`: when `task-1` and `main` edit the same line of `TASK-1`'s file, `_rebase_conflicted_branches` starts one session in `rebase` mode in the `task-1` worktree (checked through the fake agent's log, as `tests/test_review_rebase_session.py` does); when that agent resolves the file, `task-1` contains `main` and `chitty list` shows no conflict marker for `TASK-1`.
- [ ] Same file: when the fake agent exits non-zero, `task-1` is back at its old tip with no rebase in progress and stderr has `not rebased TASK-1:`.
- [ ] Regression tests: `tests/test_review_rebase_session.py` and `tests/test_review_merge.py` pass.

## Summary

Replaced by `TASK-10130`: the work or review step resolves the conflict itself (decided with the person, 2026-11-28).

## History

- 2026-11-28T20:03:37Z mellow-pearl-adder → cold-read
- 2026-11-28T20:03:45Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T20:04:47Z mellow-pearl-adder: changed description
- 2026-11-28T20:04:47Z mellow-pearl-adder cold-read → backlog
- 2026-11-28T20:04:49Z mellow-pearl-adder: renumbered from TASK-THPCTW
- 2026-11-28T21:18:25Z mellow-pearl-adder: changed summary
- 2026-11-28T21:18:25Z mellow-pearl-adder backlog → dropped
