---
title: Off `main`, renumber only the provisional tickets the branch adds
status: done
priority: high
created: 2026-11-27
---

## Description

### Why

Decided (the person, 2026-11-26): sequential numbers are for humans, who start dealing with a ticket when it first reaches `main`. So off `main`, bare renumbering should give numbers only to provisional tickets the branch adds.

Today `Repo.renumber_provisional()` (`src/chitty/store.py`), via `_plan_provisional_renumbering(None)`, selects every provisional ticket on disk. Off `main`, a provisional ticket is read from the working tree (`ticket_source`, `src/chitty/ticket_source.py`) but a regular ticket unchanged from `main` is read from `main`, so `_guard_untouched_disk_links` treats it as unwritable. So one provisional ticket already on `main` that a regular ticket links to stops every landing. On 2026-11-26 this put eight reviewed tickets in `error` (`cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on`) and stopped planners' bare `chitty renumber` (`TASK-10074`). It also renumbered tickets that were already `done` on `main` (`TASK-A48DB7` became `TASK-10042`), so their old IDs in notes stopped resolving.

Provisional tickets reach `main` by plan branches landed by hand (`TASK-340`) and stay provisional; that is accepted. Bare `chitty renumber` on `main` still renumbers them all.

### Change

In `_plan_provisional_renumbering`, when `candidates is None`, Git is in use and the current branch is not the configured main branch (detached HEAD included): select a provisional ticket only if `main` has no file for its ID (`self._ref_ticket_files(f"refs/heads/{main}", task_id)` is empty; a branch ticket whose ID is also on `main` counts as on `main`). On `main` and outside Git, selection is unchanged. Explicit candidates (`chitty renumber PATH`) are unchanged. The runner's landing (`_renumber_and_fast_forward` in `src/chitty/run.py`) and bare `chitty renumber` both call `renumber_provisional()`, so both change. Update the bare-`renumber` entry in `docs/plan/cli.md` to say which tickets it renumbers on and off `main`.

`TASK-WPDMDY` (reviewed, not yet landed) also edits `_plan_provisional_renumbering` and adds `renumber_all`, which calls `renumber_provisional()`; whichever lands second resolves the small conflict.

Out of scope: renumbering provisional tickets already on `main` automatically; changing `ticket_source`; the link guards themselves.

## Acceptance Criteria

- [x] In `tests/test_renumber_provisional.py`, a Hypothesis property test (`@settings(max_examples=examples(5), deadline=None)`, in the `os.chdir` and `tempfile.mkdtemp` style of `test_renumber_is_idempotent`) draws 0 to 3 provisional tickets on `main` and 1 to 3 added on a branch made from `main` afterwards, and whether a regular ticket on `main` has `depends_on` naming one of the `main` provisional tickets (only when there is one). `build_provisional_repo` puts every ticket on `main`, so add a helper that builds this split. Bare `chitty renumber` on the branch exits 0 and renumbers exactly the branch-added tickets, and every file that was on `main` keeps its bytes. Fails today: the `main` tickets are renumbered too, or the link raises.
- [x] In `test_branch_containing_main_renumbers_and_commits`, the branch `fresh` also adds one provisional ticket; bare `chitty renumber` there renumbers only that one, so its expected line count changes from 2 to 1 (today it renumbers all three). Regression tests: `test_main`, `test_json`, `test_off_main` and the outside-Git tests pass unchanged, and `make check` passes.

## Plan

Add a split-main/branch property test and update the branch regression, verify they fail before the fix, then restrict implicit selection off main by checking main refs. Update the CLI design and run formatting and checks.

## Notes

Before the fix, the split property fails with cannot renumber because TASK-1 links to the main provisional ticket; the branch regression fails with three lines instead of one.

Reviewed: Implementation and complete diff meet the criteria.
1: pass - make check passes; the split-repository property test fails on the merge base with exit 1 because TASK-1 links to the main provisional ticket.
2: pass - make check passes (1326 tests); the updated branch test fails on the merge base with 3 output lines instead of 1. The unchanged regression tests pass in make check.

## Summary

Bare renumber now selects only provisional IDs absent from main when off main, preserving main ticket files and links. Added split-repository property coverage and updated the CLI design. make check passed; both new regression scenarios failed before the fix.

## History

- 2026-11-27T08:49:05Z mellow-amber-wren → backlog
- 2026-11-27T08:49:06Z mellow-amber-wren: changed notes
- 2026-11-27T08:49:50Z mellow-amber-wren backlog → planning
- 2026-11-27T08:50:57Z mellow-amber-wren: changed title, description
- 2026-11-27T08:51:09Z mellow-amber-wren: changed acceptance criteria
- 2026-11-27T08:51:11Z mellow-amber-wren planning → cold-read
- 2026-11-27T08:52:30Z mellow-amber-wren: changed description, acceptance criteria
- 2026-11-27T08:52:30Z mellow-amber-wren cold-read → planning
- 2026-11-27T08:52:46Z mellow-amber-wren: replaced notes
- 2026-11-27T08:52:46Z mellow-amber-wren planning → todo
- 2026-11-27T08:55:09Z mellow-amber-wren: changed priority
- 2026-11-27T09:01:39Z plucky-ochre-stoat todo → doing
- 2026-11-27T09:05:53Z plucky-ochre-stoat: wrote the plan
- 2026-11-27T09:06:32Z plucky-ochre-stoat: changed notes
- 2026-11-27T09:09:33Z plucky-ochre-stoat: changed summary
- 2026-11-27T09:12:29Z plucky-ochre-stoat doing → review
- 2026-11-27T09:18:29Z eager-dusky-adder: changed notes; ticked acceptance criteria
- 2026-11-27T09:18:29Z eager-dusky-adder review → done
