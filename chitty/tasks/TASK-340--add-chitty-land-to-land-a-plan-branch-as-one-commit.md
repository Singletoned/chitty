---
title: Add `chitty land` to land a `plan/` branch as one commit
status: done
created: 2026-11-16
---

## Description

Ticket bookkeeping floods `main` (755 of 824 commits in 24 hours on 2026-11-22), and planners squash and fast-forward `plan/` branches by hand. Direction from the person, 2026-11-22: plan on a branch and squash it before merging, with a tool doing the steps. `TASK-521` lets `chitty show` and `chitty edit` work on `plan/` branches.

Add `chitty land` (no arguments), run in a `plan/` worktree. In order, it:

1. Refuses unless the branch starts `plan/`, the worktree has no uncommitted changes (`git.uncommitted_paths`), and every path the branch changes since its merge base with `main` is a ticket file: anywhere under `chitty/<context>/` (including `archive/`) for a configured context, with a name `ids.parse_filename` accepts. An empty branch is refused too.
2. Rebases onto `main` with `git.rebase_onto`; on conflict, aborts the rebase (`git.abort_rebase`) and refuses, naming the conflicting paths.
3. Renumbers provisional tickets with `Repo(worktree, config).renumber_provisional()`, as `_renumber_and_fast_forward` in `src/chitty/run.py` does. If its result lists any `skipped` tickets, refuses, naming them, so no provisional ID lands.
4. Squashes every commit since `main` into one: `git reset --soft main`, stage the ticket directories (renumbering commits only when `autocommit` is on), and commit, with subject `chitty: plan <IDs>`, listing, sorted and comma-separated, the IDs (from `ids.parse_filename`) of every ticket file that differs between `main` and the branch after renumbering (added, modified or deleted).
5. Holding `locks.main_checkout_lock`, checks the main checkout (`git.main_checkout`) is on `main` and clean (`git.require_clean`), then `git.fast_forward`s it to the branch. If `main` moved meanwhile, the fast-forward fails loudly.

Refusals from step 3 on leave the branch rebased; a rerun starts again. It runs no setup or check commands: the branch changes only ticket files, which Chitty validated as it wrote them. It prints the landed commit and keeps the branch and worktree. Logic goes in a new `src/chitty/land.py` (stub its function first so tests fail on behaviour, not import); `cli.py` only calls it.

Out of scope: `task-<n>` and `hotfix/` branches, the runner's own commits on `main`, and the guide change (`TASK-10088`).

## Acceptance Criteria

- [x] Property test in `tests/test_land.py` (Hypothesis, real Git repositories in temp dirs, a small `examples(n)` count with `deadline=None`; make provisional tickets as `tests/test_landing.py` does): vary the number of tickets added or edited on a `plan/` branch (1–3, some provisional), `autocommit` on or off, and whether `main` gained an unrelated ticket-only commit before `land`; after `land`, `main` has exactly one commit beyond the tip it had when `land` started, its subject is `chitty: plan <IDs>` listing every changed ticket by its final ID, no provisional IDs remain, and every non-ticket file and every ticket body matches the branch before landing. Fails while `land` is a stub
- [x] Test in `tests/test_land.py`: `land` refuses, leaving `main` and the branch tips unchanged, for each of: a branch not starting `plan/`, uncommitted changes, a changed path that is not a ticket file (for example `chitty/tasks/notes.txt`), a branch with no commits beyond `main`, and a rebase conflict on a ticket file (with no rebase left in progress)
- [x] Regression tests: `make check` passes

## Plan

Strengthen the landing property test to compare complete tracked-file snapshots before and after landing, accounting explicitly for provisional renumbering and an unrelated main commit; verify against a stub, format, and run checks.

## Notes

Property test failed against the landing stub with NotImplementedError before implementation. Decided: an empty net ticket diff is refused even if the branch has commits, because there is nothing to squash into a landing commit.

Review failed (tests): The property test does not verify all the preservation guarantees required by criterion 1.
1: fail - `tests/test_land.py::TestPlanLand::test_land_tickets` checks only body substrings of selected tickets and their provisional markers; it never compares every ticket body or any non-ticket file against the pre-land branch, nor checks all tickets for provisional IDs. Capture and compare the complete relevant snapshots (accounting for renumbering and the unrelated main commit), and assert no provisional IDs remain. In a temporary merge-base worktree with the test copied and a `land` stub, `PYTHONPATH=<worktree>/src:<worktree> pytest -q tests/test_land.py::TestPlanLand::test_land_tickets` failed with `NotImplementedError: landing stub`.
2: pass - `make check` passed the refusal subtests; copied to the temporary merge-base worktree with a stub, `test_refusals` failed all five subtests with `NotImplementedError`.
3: pass - `make check`: 1366 passed, 733 subtests passed.

The strengthened property failed against a landing stub. Hypothesis exposed invalid existing fixtures when edits and provisional renumbering or an unrelated main commit coincided; the fixtures now contain valid ticket bodies. Renumbering appends a history event, so the snapshot comparison removes exactly that event before comparing the provisional ticket body.

Reviewed: The strengthened snapshots address the prior review finding.
1: pass - `make check` passed the property; copying the test into a temporary merge-base worktree with a `land` stub and running `PYTHONPATH=<base>/src:<base> python -m pytest -q tests/test_land.py::TestPlanLand::test_land_tickets` failed with `NotImplementedError: landing stub`.
2: pass - `make check` passed all refusal subtests; the same temporary stub run of `test_refusals` failed each of the five subtests with `NotImplementedError: landing stub`.
3: pass - `make check`: 1370 passed, 745 subtests passed.

## Summary

Implemented ticket-only plan branch landing. Strengthened the property test to compare all tracked non-ticket files and ticket bodies, including the unrelated main commit, and verify all final ticket IDs are numeric. The property fails against a stub; make check passes.

## History

- 2026-11-16T09:50:22Z intrepid-coral-raven → backlog
- 2026-11-22T22:09:51Z plucky-umber-wren: changed description
- 2026-11-22T22:09:51Z plucky-umber-wren backlog → planning
- 2026-11-22T22:51:30Z plucky-umber-wren: changed dependencies
- 2026-11-22T22:52:42Z plucky-umber-wren: changed description
- 2026-11-23T08:24:39Z plucky-umber-wren: changed notes
- 2026-11-23T10:54:21Z witty-russet-gannet: changed notes
- 2026-11-25T22:57:15Z calm-ochre-quail: changed notes
- 2026-11-27T08:25:57Z chitty planning → to-plan
- 2026-11-27T12:37:48Z youthful-ebony-adder to-plan → planning
- 2026-11-27T12:37:55Z youthful-ebony-adder: changed title, description
- 2026-11-27T12:38:17Z youthful-ebony-adder: replaced notes; changed dependencies, acceptance criteria
- 2026-11-27T12:38:17Z youthful-ebony-adder planning → cold-read
- 2026-11-27T12:43:50Z youthful-ebony-adder: changed description
- 2026-11-27T12:43:50Z youthful-ebony-adder cold-read → planning
- 2026-11-27T12:44:07Z youthful-ebony-adder: changed acceptance criteria
- 2026-11-27T12:44:07Z youthful-ebony-adder planning → cold-read
- 2026-11-27T12:44:35Z youthful-ebony-adder: changed description
- 2026-11-27T12:45:53Z youthful-ebony-adder: changed description
- 2026-11-27T12:45:53Z youthful-ebony-adder cold-read → planning
- 2026-11-27T12:46:00Z youthful-ebony-adder: changed acceptance criteria
- 2026-11-27T12:46:00Z youthful-ebony-adder planning → cold-read
- 2026-11-27T12:46:16Z youthful-ebony-adder: changed description
- 2026-11-27T12:46:44Z youthful-ebony-adder: changed description
- 2026-11-27T12:46:44Z youthful-ebony-adder cold-read → todo
- 2026-11-27T12:48:10Z youthful-ebony-adder: changed description
- 2026-11-27T13:58:13Z rosy-bronze-zander todo → doing
- 2026-11-27T14:01:42Z rosy-bronze-zander: wrote the plan
- 2026-11-27T14:07:34Z rosy-bronze-zander: changed notes
- 2026-11-27T14:12:47Z rosy-bronze-zander: changed summary
- 2026-11-27T14:14:56Z rosy-bronze-zander doing → review
- 2026-11-27T22:58:20Z intrepid-amber-otter: changed acceptance criteria, notes
- 2026-11-27T22:58:20Z intrepid-amber-otter review → doing
- 2026-11-27T23:10:04Z quick-amber-badger: wrote the plan
- 2026-11-27T23:14:09Z quick-amber-badger: changed notes
- 2026-11-27T23:14:11Z quick-amber-badger: changed summary
- 2026-11-27T23:16:19Z quick-amber-badger doing → review
- 2026-11-27T23:22:16Z able-pearl-ibis: changed notes; ticked acceptance criteria
- 2026-11-27T23:22:16Z able-pearl-ibis review → done
