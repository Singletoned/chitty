---
title: Rebase a ticket branch whose ticket changed on both it and `main`, when Git can do it alone
status: planning
labels:
  - bug
created: 2026-11-28
---

## Description

Decided with the person, 2026-11-28: when a ticket changed on both its `task-<n>` branch and `main`, the runner rebases the branch onto `main` and resolves any conflicts; one such ticket never stops the loop. This ticket does the rebase Git can do alone; the follow-up ticket "Hand ticket-branch rebase conflicts to the rebase agent" adds the agent.

Evidence: in echonomicon a setup upgrade on `main` rewrote every ticket's front matter (`parent:` to an `epic:` label). Six open ticket branches had also edited their own ticket, so each became "changed on both" (`ticket_source` in `src/chitty/ticket_source.py`). `chitty next` skips such a ticket (`skip_reason` in `src/chitty/selection.py`), so it waits forever, and inside its worktree even the worker's `chitty edit <id> -s review` fails (reproduced 2026-11-28). The six were rebased by hand.

Change: new `_rebase_conflicted_branches(main_repo: Repo) -> None` in `src/chitty/run.py`, called in `run` right after `_remove_merged_branches`:

- Take each listed ticket whose `StoredTask.conflict` reads "changed on both `task-<n>` and `main`" and whose `task-<n>` branch already has a worktree (`git.worktree_for_branch`; skip when `None`, never create one).
- Skip it, printing `not rebased <id>: <reason>`, for the reasons `_remove_merged_branches` uses: run lock held, uncommitted changes, rebase or merge in progress.
- Otherwise `git.rebase_onto(worktree, main_branch)`. On conflicts, abort the rebase and print `not rebased <id>: rebase onto main conflicts in <paths>`. Write nothing to the ticket and raise nothing, so selection goes on as today.

Out of scope: agent help with conflicts (follow-up), "diverged refs" conflicts, and branches of `done` or `dropped` tickets that never landed (`TASK-10113`).

## Acceptance Criteria

- [ ] New `tests/test_run_rebases_conflicted_branches.py`, a `LandingTestCase` calling `_rebase_conflicted_branches(main_repo)` directly as `tests/test_run_removes_merged_branches.py` does: `TASK-1` is `doing` on `task-1` with a worktree and its ticket edited there; `main` then edits a different line of the same ticket file. After the call, `chitty list` shows no conflict marker for `TASK-1`, and `chitty show TASK-1` reads the branch copy containing `main`'s change.
- [ ] Same file: when the two edits touch the same line, the call leaves `task-1` at its old tip with no rebase in progress and prints `not rebased TASK-1: rebase onto main conflicts in` on stderr; with a held run lock or uncommitted changes in the worktree it rebases nothing and prints the matching reason.
- [ ] Regression tests: `tests/test_run_removes_merged_branches.py`, `tests/test_run_work_rebases.py` and `tests/test_property_listing_conflicts.py` pass.

## Notes

Back to planning 2026-11-28: the person asked why the work agent does not resolve the conflict as part of its work instead of a separate pre-selection rebase. Replan around that.

## History

- 2026-11-28T13:02:10Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:10Z mellow-pearl-adder: changed notes
- 2026-11-28T20:02:07Z mellow-pearl-adder backlog → planning
- 2026-11-28T20:02:09Z mellow-pearl-adder: replaced notes; changed title, labels, description
- 2026-11-28T20:02:16Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T20:02:16Z mellow-pearl-adder planning → cold-read
- 2026-11-28T20:03:23Z mellow-pearl-adder cold-read → planning
- 2026-11-28T20:03:24Z mellow-pearl-adder: changed title, description, acceptance criteria
- 2026-11-28T20:03:26Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T20:03:26Z mellow-pearl-adder planning → todo
- 2026-11-28T20:22:34Z mellow-pearl-adder: changed notes
- 2026-11-28T20:22:34Z mellow-pearl-adder todo → to-plan
- 2026-11-28T21:18:18Z mellow-pearl-adder to-plan → planning
