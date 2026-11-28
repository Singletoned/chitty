---
title: Let the work or review step resolve a ticket that changed on both its branch and `main`
status: done
labels:
  - bug
created: 2026-11-28
---

## Description

Decided with the person, 2026-11-28: when a ticket changed on both its own `task-<n>` branch and `main`, the agent that works or reviews it resolves the conflict as part of that work. No separate step rebases it first.

Evidence: in echonomicon a setup upgrade on `main` rewrote every ticket's front matter. Six ticket branches had also edited their own ticket, so each became "changed on both" and stopped being picked; they were rebased by hand. Today `ticket_source` (`src/chitty/ticket_source.py`) raises `SourceConflict` for this case, so `Repo.find`, `source_copy` and every runner step that reads the ticket fail; only the listing catches it, and `skip_reason` (`src/chitty/selection.py`) then skips the ticket.

Change:

- `ticket_source`: when the changed-on-both ref it chose is the ticket's own local branch (`task-<n>`), return it (or `WORKING_TREE` when that is the current branch, as today) instead of raising. Its copy is the one that counts while the branch exists; `main`'s change is merged in when the branch is rebased. A remote ref, and "diverged refs", still raise.
- `_rebase_work_worktree` (`src/chitty/run.py`) stops with the rebase in progress for conflicts in ticket files as it already does for code, and for a selected `todo` ticket as well as `doing` and `error`, so the worker resolves them with Git (as `roles/rebase.md` says) before running `chitty`. It still aborts when the worktree had uncommitted changes.
- Review needs no change: `_prepare_review` already hands rebase conflicts to a rebase agent.

Out of scope: branches of `done` or `dropped` tickets, which no agent picks.

## Acceptance Criteria

- [x] Property in `tests/test_property_ticket_source.py` (Hypothesis): in drawn cases where today's rule raises "changed on both" for a chosen ref, `ticket_source` returns that ref (or `WORKING_TREE` when it is the current branch) when the ref is the ticket's own local branch, and still raises `SourceConflict` when it is a remote ref. Fails today.
- [x] In `tests/test_property_listing_conflicts.py`, update the "both" state and `test_next_skips_conflict_and_show_still_fails` (rename it): a ticket changed on both `task-<n>` and `main` lists with no conflict marker and the branch copy's title, `chitty next` picks it, and `chitty show` reads the branch copy. "Diverged refs" tickets keep their marker and are still skipped. Fails today.
- [x] In `tests/test_run_work_rebases.py`, new cases like `test_conflict_doing_starts_agent_with_rebase`, for `doing` and for `todo`, where `task-1` and `main` both edit the same line of `TASK-1`'s file: `chitty run --mode work` starts the agent with the rebase in progress and the rebase prompt (`assert_stopped`), and records no `Runner error (rebase)`. Regression tests: the rest of that file and `tests/test_review_rebase_session.py` pass.

## Plan

Update source-selection and runner regression tests first and confirm failures; prefer the local ticket branch on changed-on-both, leave clean worktree conflicts for the work agent including todo tickets, then update outdated tests and design notes, format and run checks.

## Notes

Regression tests confirmed against unfixed behavior: source property, listing/next/show, and both doing and todo ticket rebase cases all failed as expected.

Reviewed: complete diff inspected; make check passed (1425 tests).
1: pass - test_property_ticket_source.py passed; on merge-base with branch tests it failed with SourceConflict for the local branch; remote conflict cases pass.
2: pass - test_property_listing_conflicts.py passed; on merge-base its property failed on the conflict marker and next/show test selected TASK-2 instead of TASK-1.
3: pass - test_run_work_rebases.py and test_review_rebase_session.py passed; on merge-base both new ticket-conflict cases failed with changed on both instead of starting the agent.

## Summary

Local ticket branches remain authoritative when both branch and main changed the ticket; remote and diverged conflicts remain errors. Clean worktrees hand ticket and code rebase conflicts to work agents, including todo tickets. Updated regression coverage and existing conflict fixtures. make check passed (1425 tests); new regression cases failed before the fix.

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
- 2026-11-28T21:18:21Z mellow-pearl-adder: replaced notes; changed title, description, acceptance criteria
- 2026-11-28T21:18:23Z mellow-pearl-adder planning → cold-read
- 2026-11-28T21:18:37Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T21:18:37Z mellow-pearl-adder cold-read → planning
- 2026-11-28T21:18:39Z mellow-pearl-adder planning → cold-read
- 2026-11-28T21:21:29Z mellow-pearl-adder cold-read → planning
- 2026-11-28T21:21:32Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T21:21:35Z mellow-pearl-adder planning → cold-read
- 2026-11-28T21:21:50Z mellow-pearl-adder cold-read → planning
- 2026-11-28T21:21:53Z mellow-pearl-adder planning → todo
- 2026-11-28T22:18:11Z quick-coral-eel todo → doing
- 2026-11-28T22:20:26Z quick-coral-eel: wrote the plan
- 2026-11-28T22:20:57Z quick-coral-eel: changed notes
- 2026-11-28T22:28:24Z quick-coral-eel: changed summary
- 2026-11-28T22:30:16Z quick-coral-eel doing → review
- 2026-11-28T22:36:54Z intrepid-coral-stoat: changed notes; ticked acceptance criteria
- 2026-11-28T22:36:54Z intrepid-coral-stoat review → done
