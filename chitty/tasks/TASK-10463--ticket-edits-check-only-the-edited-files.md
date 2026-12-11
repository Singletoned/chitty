---
title: 'Ticket edits: check only the edited files'
status: done
priority: high
difficulty: medium
created: 2026-12-11
moved_from: TASK-R7K3NQ
---

## Description

Every ticket write is slow, and gets slower as a repository grows: `chitty edit` takes 2.5 s in this repository (about 1,200 ticket files) and about 7 s in circuitry. A profile of one edit shows 5.4 of 6.3 s in `fix` and `check` (`src/chitty/check.py`), called from `Repo._commit` in `src/chitty/store.py` with only the edited paths. `check()` still runs the per-file checks on every ticket file, mostly `_markdown_warnings` (4.5 s of Markdown parsing), and only filters the results down to the given paths at the end.

Change: when `check()` is given paths, run the checks that depend only on one ticket (Markdown, priority, note references, criteria count, spec length, file size, Notes length, cold-read count, stale filename) only on those files. Checks across tickets (duplicate IDs, references, dependency cycles) still read every file. The result stays the same.

Out of scope: speeding up `chitty check` with no paths; Git and subprocess time.

## Acceptance Criteria

- [x] Regression test (passes before and after the change): new Hypothesis property test `tests/test_check.py::test_check_paths_matches_filtered_full_check`: for generated repositories with all contexts selected (tickets with and without single-ticket problems, duplicate IDs, references to missing tickets, dependency cycles) and any non-empty subset of their ticket paths, `check(repo, contexts, paths)` returns exactly the problems of `check(repo, contexts, [])` whose path is in that subset, compared as multisets.
- [x] New test `tests/test_check.py::test_check_paths_parses_markdown_only_for_given_paths`: in a repository with 20 tickets, `check()` given one path calls `_markdown_warnings` once (count the calls with `monkeypatch`).

## Plan

Add a generated multiset equivalence regression and a Markdown call-count test; verify both against existing behaviour. Restrict per-ticket checks to requested paths while retaining whole-repository parsing and cross-ticket checks, then run formatting and checks.

## Notes

### 2026-12-11T11:44:43Z calm-russet-adder

Before the fix, the multiset regression passed and the call-count test failed with 20 Markdown calls instead of one. Both pass after the fix; make check and make test pass.

### 2026-12-11T11:52:48Z witty-ginger-raven

Reviewed: Checks and tests pass.
1: pass - make test runs the generated multiset equivalence regression.
2: pass - make test passes the call-count test; on the merge base with the test applied, pytest reported 19 extra calls instead of one. make check passes.

## Summary

Single-ticket checks now run only for selected paths; repository-wide dependency and duplicate checks still see every ticket. Added generated equivalence and Markdown call-count tests. Verified make check and make test.

## History

- 2026-12-11T10:01:33Z youthful-russet-wren → planning
- 2026-12-11T10:01:40Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:01:42Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:02:05Z youthful-russet-wren: cold read
- 2026-12-11T10:02:09Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:02:19Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:02:22Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:02:47Z youthful-russet-wren: cold read
- 2026-12-11T10:02:50Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:02:56Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:16:58Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:17:24Z youthful-russet-wren: cold read
- 2026-12-11T10:17:27Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:18:03Z youthful-russet-wren planning → todo
- 2026-12-11T10:18:12Z youthful-russet-wren: renumbered from TASK-R7K3NQ
- 2026-12-11T11:39:00Z calm-russet-adder todo → doing
- 2026-12-11T11:41:20Z calm-russet-adder: ran work with agent_command
- 2026-12-11T11:41:37Z calm-russet-adder: wrote the plan
- 2026-12-11T11:44:43Z calm-russet-adder: changed notes, summary
- 2026-12-11T11:46:48Z calm-russet-adder: changed owner
- 2026-12-11T11:46:48Z calm-russet-adder doing → review
- 2026-12-11T11:50:00Z witty-ginger-raven: ran review with agent_command
- 2026-12-11T11:52:48Z witty-ginger-raven: changed notes; ticked acceptance criteria
- 2026-12-11T11:52:48Z witty-ginger-raven review → done
