---
title: Refused `chitty land` restores the branch it rewrote
status: done
labels:
  - bug
  - epic:TASK-10154
created: 2026-12-02
---

## Description

`chitty land` (`land()` in `src/chitty/land.py`) rebases the branch, renumbers provisional tickets, runs `git reset --soft <main>` and stages the squashed diff, and only then checks scope (`changes outside <ID>`), finds the ticket file, runs `chitty check`, and checks the main checkout. A refusal at any of those later steps leaves the branch reset to `main` with the squashed changes staged. Re-running `land` then fails with `uncommitted changes`, and an agent may discard the staged work. Seen in echonomicon on 2026-12-02 (chitty 0.10.0) on a `task-22` branch that also held a new ticket and an edit to another ticket.

Fix: after the existing `uncommitted changes` check, record the branch `HEAD` (before the rebase). If anything raises from the rebase up to the fast-forward of `main` (`git.fast_forward`), run `git reset --hard <recorded tip>`, then `git clean -fd` (not `-x`) in the worktree, then re-raise the original error unchanged. The clean is safe because `land` already refuses to start with untracked files, and it removes files the renumbering wrote but did not commit. Never roll back once `git.fast_forward` has returned, because `main` then holds the squash. Keep the existing conflict path (`git.abort_rebase`) before the reset.

Out of scope: moving the scope check before the rebase (the rollback covers every refusal, including future ones); ID allocation side effects of renumbering; `chitty run` landing (`src/chitty/run.py`), which has its own squash rollback in `git.squash_bookkeeping`.

No property test: the refusal reasons are a small fixed set, each listed and tested.

## Acceptance Criteria

- [x] `tests/test_land.py::TestTaskLand::test_task_land_guards` also asserts, for each refusing reason (`other-ticket`, `non-ticket`, `invalid`, and a new `main-dirty` reason that leaves an untracked file in the main checkout), that the worktree `HEAD` equals its value before `land` and that `git status --porcelain` in the worktree is empty. It fails without the fix for at least `other-ticket`. Regression tests: `tests/test_land.py::TestPlanLand::test_refusals`, `tests/test_land.py::TestPlanLand::test_land_tickets`.

## Plan

Extend the existing refusal test to capture the original branch tip and cleanliness, including a dirty main checkout; confirm it fails before the fix. Restore the original tip and remove untracked renumbering files on any failure through fast-forward, retaining conflict abort; run the focused regression tests and checks.

## Notes

### 2026-12-03T00:20:17Z zesty-navy-lapwing

Decided: acceptance criterion test class names -> use the existing module-level tests, because the named tests are not currently inside classes.

### 2026-12-03T00:20:36Z zesty-navy-lapwing

Before the fix, pytest tests/test_land.py::test_task_land_guards failed for other-ticket, non-ticket and invalid because HEAD had moved; main-dirty also revealed its expected error text is working tree is dirty.

### 2026-12-03T00:27:16Z able-coral-falcon

Reviewed: rollback and refusal coverage meet the ticket requirements.
1: pass - `.venv/bin/pytest -q tests/test_land.py::test_task_land_guards tests/test_land.py::test_refusals tests/test_land.py::test_land_tickets` passed (3 tests, 10 subtests). Applied the test diff to a temporary merge-base worktree and ran `PYTHONPATH="$tmp/src" .venv/bin/pytest -q tests/test_land.py::test_task_land_guards` using the review checkout's absolute pytest path: all four refusal subtests failed on the original HEAD assertion without the fix.

## Summary

Landing now restores the original branch tip and removes untracked files after a refusal before fast-forward. Refusal tests cover dirty main and verify the original tip and clean worktree; the land test suite and make check pass.

## History

- 2026-12-02T15:48:28Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:28Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:45Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:38Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T18:10:41Z kind-ebony-gannet: changed labels
- 2026-12-02T20:08:51Z plan-loop: changed owner
- 2026-12-02T20:08:51Z plan-loop to-plan → planning
- 2026-12-02T20:09:59Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T20:09:59Z plan-loop planning → cold-read
- 2026-12-02T20:11:44Z plan-loop: changed description
- 2026-12-02T20:11:44Z plan-loop cold-read → planning
- 2026-12-02T20:11:47Z plan-loop planning → to-approve
- 2026-12-02T22:46:54Z human: changed owner
- 2026-12-02T22:46:54Z human to-approve → todo
- 2026-12-03T00:17:55Z zesty-navy-lapwing todo → doing
- 2026-12-03T00:20:17Z zesty-navy-lapwing: changed notes; wrote the plan
- 2026-12-03T00:20:36Z zesty-navy-lapwing: changed notes
- 2026-12-03T00:21:34Z zesty-navy-lapwing: changed summary; ticked acceptance criteria
- 2026-12-03T00:23:26Z zesty-navy-lapwing doing → review
- 2026-12-03T00:27:16Z able-coral-falcon: changed notes
- 2026-12-03T00:27:16Z able-coral-falcon review → done
