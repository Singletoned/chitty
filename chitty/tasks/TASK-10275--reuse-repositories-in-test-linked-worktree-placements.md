---
title: Reuse repositories in `test_linked_worktree_placements`
status: done
labels:
  - epic:TASK-10152
created: 2026-12-03
moved_from: TASK-Y4HRZR
---

## Description

`tests/test_ticket_placement_reads.py::test_linked_worktree_placements` takes 42 s (median of the 30 newest `check` reports, 2026-12-03). It builds a new Git repository for each of 81 cases, but the cases differ only in an uncommitted edit, so most builds repeat.

Build the repository once for each `kind` and `placement`, then run the edits on it in the order `none`, `main`, `linked`, with a new `Repo` each time. Undo the `main` edit (`git checkout -- .` in the root) before `linked`, so no case sees another case's edit. Keep every assertion and the existing expectation rules (placement `i`, kind 4, the `linked` edit). A trial cut Git calls from 2,598 to 1,878 with every case passing. The cases `linked` for placements `f` and `i` skip themselves today (no file to edit) and still do. Start each case from the unedited expectation that `place` returned.

Out of scope: sharing a repository between kinds, the other tests in the file and `tests/ticket_placements.py`. No new property: the cases are a small fixed set, all listed.

## Acceptance Criteria

- [x] `mkdir -p tmp; rm -f tmp/trace; GIT_TRACE=$PWD/tmp/trace .venv/bin/pytest -q -n 0 tests/test_ticket_placement_reads.py::test_linked_worktree_placements && grep -c 'trace: built-in: git' tmp/trace` passes with 81 subtests and prints under 2000 (2598 on 2026-12-03 without the change).

## Plan

Create one repository and linked checkout per kind and placement; run none, main, then linked edits with fresh expectations and Repo instances, resetting the main edit before the linked case. Run the specified Git trace test, formatting and checks.

## Notes

### 2026-12-03T20:33:10Z mellow-zinc-jay

Reviewed: Repository reuse preserves the existing cases and expectations.
1: pass - The specified Git trace command passed 81 subtests and counted 1806 Git calls; on the merge-base the same test passed but counted 2523, exceeding the under-2000 requirement. make check passed.

## Summary

Reused each kind and placement repository across edit cases, resetting the main edit and starting each case with fresh expectations and a new Repo. The required trace test passed all 81 subtests with 1,806 Git calls; make check passed.

## History

- 2026-12-03T12:35:12Z plan-loop → planning
- 2026-12-03T12:35:39Z plan-loop planning → cold-read
- 2026-12-03T12:41:09Z plan-loop: changed description
- 2026-12-03T12:41:09Z plan-loop cold-read → planning
- 2026-12-03T12:41:26Z plan-loop: changed acceptance criteria
- 2026-12-03T12:43:18Z plan-loop planning → cold-read
- 2026-12-03T12:43:21Z plan-loop cold-read → to-approve
- 2026-12-03T12:43:26Z plan-loop: renumbered from TASK-Y4HRZR
- 2026-12-03T19:32:23Z human: changed owner
- 2026-12-03T19:32:23Z human to-approve → todo
- 2026-12-03T20:25:07Z eager-teal-stoat todo → doing
- 2026-12-03T20:27:03Z eager-teal-stoat: wrote the plan
- 2026-12-03T20:27:45Z eager-teal-stoat: changed summary; ticked acceptance criteria
- 2026-12-03T20:29:18Z eager-teal-stoat doing → review
- 2026-12-03T20:33:10Z mellow-zinc-jay: changed notes
- 2026-12-03T20:33:10Z mellow-zinc-jay review → done
