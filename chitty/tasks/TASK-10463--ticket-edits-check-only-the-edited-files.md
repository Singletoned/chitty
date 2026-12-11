---
title: 'Ticket edits: check only the edited files'
status: todo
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

- [ ] Regression test (passes before and after the change): new Hypothesis property test `tests/test_check.py::test_check_paths_matches_filtered_full_check`: for generated repositories with all contexts selected (tickets with and without single-ticket problems, duplicate IDs, references to missing tickets, dependency cycles) and any non-empty subset of their ticket paths, `check(repo, contexts, paths)` returns exactly the problems of `check(repo, contexts, [])` whose path is in that subset, compared as multisets.
- [ ] New test `tests/test_check.py::test_check_paths_parses_markdown_only_for_given_paths`: in a repository with 20 tickets, `check()` given one path calls `_markdown_warnings` once (count the calls with `monkeypatch`).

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
