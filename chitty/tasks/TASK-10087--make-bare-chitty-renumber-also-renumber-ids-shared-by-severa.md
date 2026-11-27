---
title: Make bare `chitty renumber` also renumber IDs shared by several files
status: done
labels:
  - bug
created: 2026-11-26
moved_from: TASK-WPDMDY
---

## Description

### Why

The person, 2026-11-26: renumbering should "renumber all the tickets that need it". Bare `chitty renumber` renumbers provisional tickets, but when two files share an ID (after a merge) it refuses with "used by more than one file" (`Repo._plan_provisional_renumbering`, `src/chitty/store.py`), and the person must find each file and run `chitty renumber <path>`.

### Change

Bare `chitty renumber` (`renumber` in `src/chitty/cli.py`; the logic in `Repo` in `src/chitty/store.py`) first checks the branch exactly as `_plan_provisional_renumbering` does, so off `main` it changes nothing for either step. Then:

1. For each group of files in one context (active and archived, as `Repo.renumber` finds `others`) sharing an ID, provisional files included, it calls the existing `Repo.renumber(path)` for every file but one. The file that keeps the ID has the earliest transition line in History (lines `HISTORY_LINE_RE` in `src/chitty/model.py` matches; a date-only line counts as midnight UTC that day; a file with none sorts last); ties go to the path that sorts first. Each call makes its own commit, as today; the command is not atomic across groups.
2. Then every provisional ticket, through the existing `renumber_provisional`. Step 1 runs first, so no provisional ID is shared by then.

Output: one `renumbered <old> -> <new> <path>` line per renumbered file, then each `check reference ...` line from step 1 once; `nothing to renumber` when there is nothing; with `--json`, a list of the renumbered tickets as bare `renumber --json` prints today. Update the command's help. The path form and the MCP `renumber` tool are unchanged.

### Out of scope

Renumbering when a branch lands (TASK-V4NQEM, which also changes the off-`main` rule); restarting numbering (TASK-W74AVC).

## Acceptance Criteria

- [ ] In `tests/test_renumber.py`, a new `CliTestCase` subclass (no Git, so numbering is sequential as on `main`) reuses a helper extracted from `TestRenumber.setUp` to make two files sharing `TASK-24`, rewrites their first History transition timestamps by hand so they differ, and adds one provisional ticket (`provisional: true` written into its file directly). Bare `chitty renumber` keeps `TASK-24` on the file with the earlier transition, gives the other file and the provisional ticket new numbers, prints one `renumbered <old> -> <new> <path>` line for each and each `check reference ...` line once; afterwards `chitty check` reports no `used by more than one file` problem. Fails without the change, because today bare `chitty renumber` refuses on the shared ID.
- [ ] In a Git repository on a branch other than `main`, bare `chitty renumber` with a shared ID changes nothing and prints the off-`main` message. Regression tests: the existing tests in `tests/test_renumber.py` and `tests/test_renumber_provisional.py` pass. `make check` passes.

## Plan

Extract the branch guard, scan each context for shared IDs and retain the earliest History transition, renumber the remaining paths before provisional tickets, and combine reporting. Add failing-first CLI coverage for duplicates, ordering, references and off-main behavior; update help and design notes, then run checks.

## Notes

Failing-first: .venv/bin/pytest tests/test_renumber.py::TestRenumberAll -q fails because bare renumber leaves the shared ID untouched. Decided: the provisional fixture receives TASK-25 and subsequent allocations start at TASK-26, because the shared TASK-24 already reserves its number.

Reviewed: implementation and complete diff checked.
1: pass - TestRenumberAll.test_shared_and_provisional passes in make check; applying the test to the merge base and running pytest tests/test_renumber.py::TestRenumberAll -q fails because the shared ID is not renumbered.
2: pass - TestRenumberAll.test_stale_branch_does_not_touch_shared_files and existing renumber tests pass in make check; make check passed (1298 tests, 684 subtests).

Runner error (landing): cannot renumber TASK-YST8KG: TASK-660 links to it in depends_on

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-wpdmdy`

Error output:

```text
Resolve the landing problem in /Users/singletoned/src/singletoned/chitty/.worktrees/task-wpdmdy or the main checkout before retrying.
```

Waiting (decided by the person, 2026-11-27): this landing failure comes from `main`, not this branch. Landing renumbered provisional tickets already on `main`; `TASK-10068` fixes that. Once `TASK-10068` is `done`, retry with `chitty run --errors`.

Rebased onto integration, preserving shared-ID renumbering and the newer handling of linked provisional tickets. `make install` and `make check` passed (1331 tests, 684 subtests). Ready for independent review.

Reviewed: complete diff and criteria checked.
1: pass - make check passes TestRenumberAll.test_shared_and_provisional; applying test changes to the merge base and running PYTHONPATH=<worktree>/src:<worktree> .venv/bin/pytest tests/test_renumber.py::TestRenumberAll -q fails that test because only the provisional ticket is renumbered.
2: pass - TestRenumberAll.test_stale_branch_does_not_touch_shared_files verifies the existing stale-branch guard; make check passes, including existing renumber regressions (1339 tests, 702 subtests).

## Summary

Bare renumber resolves shared IDs by earliest History transition before provisional IDs, reports ambiguous references once, and preserves the off-main guard. Added CLI coverage and updated help and design notes. Failing-first test and make check passed as recorded.

## History

- 2026-11-26T17:49:33Z calm-ochre-quail → backlog
- 2026-11-26T17:49:46Z calm-ochre-quail: changed description, acceptance criteria
- 2026-11-26T17:49:46Z calm-ochre-quail backlog → todo
- 2026-11-26T18:10:59Z able-umber-falcon todo → doing
- 2026-11-26T18:19:46Z able-umber-falcon: wrote the plan
- 2026-11-26T18:20:39Z able-umber-falcon: changed notes
- 2026-11-26T18:34:31Z able-umber-falcon: changed summary
- 2026-11-26T18:36:53Z able-umber-falcon doing → review
- 2026-11-26T19:00:06Z golden-violet-vole: changed notes
- 2026-11-26T19:00:06Z golden-violet-vole review → done
- 2026-11-26T19:07:53Z golden-violet-vole: changed notes
- 2026-11-26T19:07:53Z golden-violet-vole done → error
- 2026-11-27T08:55:36Z mellow-amber-wren: changed notes
- 2026-11-27T10:24:08Z upbeat-pearl-kestrel: changed notes
- 2026-11-27T10:24:08Z upbeat-pearl-kestrel error → review
- 2026-11-27T10:51:43Z sunny-pearl-wren: changed notes
- 2026-11-27T10:51:43Z sunny-pearl-wren review → done
- 2026-11-27T11:33:32Z mellow-umber-urchin: renumbered from TASK-WPDMDY
