---
title: On a planning branch, read every ticket from the current checkout
status: done
labels:
  - bug
  - epic:TASK-376
created: 2026-11-28
---

## Description

`docs/plan/principles.md` (decided 2026-11-26): off `main`, Chitty reads and writes the current branch's copy of a ticket. On a planning branch (`Repo.planning_branch()` in `src/chitty/store.py`: any branch other than `main` that is not a `task-<n>` branch), `show`, `path` and `edit` already do: `find_for_show` and `edit_current` use `_working_task`. Everything that goes through `Repo.source_of` / `_choose_source` does not: `ticket_source` (`src/chitty/ticket_source.py`) returns `main` for a numbered ticket with no newer `task-<n>` branch. Reported symptoms on planning branches:

- `chitty edit <id> -s todo` lists mentioned tickets with `main`'s status and title (`Repo.referenced_tasks` uses `lookup`).
- `chitty check` warns `skipped: read from main` for tickets edited on the branch (`src/chitty/check.py`).
- `chitty list` shows `main`'s copy; a ticket renumbered on the branch is missing from `list`.
- Renumbering provisional tickets one at a time by path leaves stale IDs in tickets renumbered earlier: `_plan_provisional_renumbering` treats a ticket whose `source_of` is not `None` as not writable, so its references are not rewritten. Reproduced 2026-11-28.

Change: give `ticket_source` a keyword-only `planning: bool` argument, with no default. When it is true, return `WORKING_TREE` before any other rule, and never raise. `_choose_source` passes `self.planning_branch() is not None and bool(self._working_ticket_files(task_id))`. A ticket with no working-tree copy keeps today's rule. Errors from gathering the inputs (`_branch_tips`, `_ref_files`) still propagate. Keep `find_for_show` and `edit_current` as they are.

Out of scope: `task-<n>` branches and `main` (unchanged); showing other branches' newer copies (`TASK-603`); cold reads from the main checkout (`TASK-10069`).

## Acceptance Criteria

- [ ] Property in `tests/test_property_ticket_source.py` (Hypothesis), a guard on the new argument (criteria 2 and 3 test the behaviour): for every drawn graph, ref maps, current branch, main tip and `provisional`/`changed_on_both` values, `ticket_source(..., planning=True)` returns `WORKING_TREE` and never raises. The existing properties pass `planning=False` and still pass.
- [ ] In `tests/test_planning_worktrees.py`, on the `plan/one` worktree after `chitty edit TASK-1 -s planning --title "Draft title"`: `chitty list --all --json` gives `TASK-1` that title and status; `chitty check` output has no `skipped: read from main`; and moving `TASK-2` (description naming `TASK-1`) to `todo` prints `TASK-1 planning Draft title`.
- [ ] In `tests/test_planning_worktrees.py`, on the `plan/one` worktree with two provisional tickets A and B, where A's description names B: `chitty renumber <A path>` then `chitty renumber <B path>` leaves A's description naming B's new number. Regression tests: the rest of `tests/test_planning_worktrees.py` and `tests/test_fix_sources.py` pass unchanged.

## Plan

Add failing property and worktree regression tests for planning-branch source selection, then pass an explicit planning flag to ticket_source when a working copy exists. Run formatting and checks, commit, and hand off for review.

## Notes

Before the fix, all three new tests failed: planning keyword unsupported, list returned the main title, and renumbered tickets were missing from list.

With planning selection disabled, the sequential-renumber regression also directly failed: A retained B’s provisional ID instead of B’s new number.

Reviewed: Complete diff inspected; make check passed (1409 tests).
1: pass - Hypothesis property passes in make check; on the merge base with the new tests, pytest test_planning_always_uses_working_tree failed with unexpected keyword argument planning.
2: pass - test_list_check_and_references_use_local_draft passes in make check; on the merge base it failed with First != Draft title.
3: pass - test_sequential_renumber_rewrites_previously_renumbered_ticket and unchanged regression tests pass in make check; on the merge base the new test failed because A retained B's provisional ID instead of TASK-4.

## Summary

Planning branches now select their working ticket copies for listings, checks, references and renumbering; missing local copies retain existing fallback. Added property and worktree regressions and updated source-selection expectations. make check passes; new regressions failed before the fix.

## History

- 2026-11-28T13:02:02Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:02Z mellow-pearl-adder: changed notes
- 2026-11-28T19:36:52Z mellow-pearl-adder backlog → planning
- 2026-11-28T19:38:22Z mellow-pearl-adder: replaced notes; changed title, labels, description
- 2026-11-28T19:38:31Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T19:38:31Z mellow-pearl-adder planning → cold-read
- 2026-11-28T19:40:22Z mellow-pearl-adder cold-read → planning
- 2026-11-28T19:40:24Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T19:40:24Z mellow-pearl-adder planning → todo
- 2026-11-28T20:05:25Z daring-zinc-urchin todo → doing
- 2026-11-28T20:07:28Z daring-zinc-urchin: wrote the plan
- 2026-11-28T20:08:01Z daring-zinc-urchin: changed notes
- 2026-11-28T20:08:45Z daring-zinc-urchin: changed notes
- 2026-11-28T20:14:21Z daring-zinc-urchin: changed summary
- 2026-11-28T20:16:16Z daring-zinc-urchin doing → review
- 2026-11-28T20:21:22Z intrepid-hazel-yellowhammer: changed notes
- 2026-11-28T20:21:22Z intrepid-hazel-yellowhammer review → done
