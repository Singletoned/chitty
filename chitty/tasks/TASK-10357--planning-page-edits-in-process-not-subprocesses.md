---
title: "Planning page: edits in-process, not subprocesses"
status: done
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10356
created: 2026-12-05
moved_from: TASK-QQGXG6
---

## Description

Each button on the planning page runs a `chitty` subprocess (`chitty show`, then `chitty edit ... --human`), which takes seconds. Make the page's reads and edits in-process through `Repo` in `src/chitty/store.py` instead (code in `src/chitty/page.py`).

- Open one `Repo` per request at `git.main_checkout()` (`Repo` caches state and is not shared across threads).
- Edits do what `chitty edit <ID> ... --human` does today: `repo.for_human_edit(id)`, then `repo.edit(id, Edit(..., human=True))`, as the `edit` command in `src/chitty/cli.py` does. `edit_arguments` becomes `page_edit(action, record, owner) -> Edit` with the same meaning: approve sets `todo` and owner `"untestable"` when the owner is `untestable`, else owner `""` (cleared); drop sets `dropped` with the summary; backlog sets `backlog`, owner `""` and the note.
- The page listing uses `Repo` the same way instead of `chitty list --json`.

Out of scope: how the page shows results.

## Acceptance Criteria

- [x] Update `tests/test_planning.py::test_edit_arguments` into `test_page_edit`: for each action, generated summaries and owners, `page_edit` returns an `Edit` with the status, owner, summary and note `edit_arguments` gave, and `human=True`.
- [x] Check: `grep -n subprocess src/chitty/page.py` finds nothing.

## Plan

Replace page subprocess calls with a request-local Repo, preserve human edit and error behavior, and test Edit mapping plus HTTP listing and actions.

## Notes

### 2026-12-05T11:29:07Z plucky-violet-falcon

The updated test_page_edit failed before implementation: page_edit could not be imported. It passes with the change.

### 2026-12-05T11:34:41Z open-teal-toad

Reviewed: In-process planning page edits and listing preserve the intended behavior.
1: pass - `.venv/bin/python -m pytest tests/test_planning.py -q` passed (44 tests); running `test_page_edit` with the branch test file against the merge base failed to import `page_edit`.
2: pass - `grep -n subprocess src/chitty/page.py` produced no matches. `make check` passed.

## Summary

Planning page lists tickets and applies human edits through request-local Repo instances. Added property and HTTP action tests; make check and make test pass.

## History

- 2026-12-05T08:52:40Z witty-silver-jay → planning
- 2026-12-05T08:53:19Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:26Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:56:10Z witty-silver-jay cold-read → planning
- 2026-12-05T08:56:13Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-QQGXG6
- 2026-12-05T09:58:46Z witty-silver-jay: changed priority
- 2026-12-05T11:23:17Z plucky-violet-falcon todo → doing
- 2026-12-05T11:25:31Z plucky-violet-falcon: wrote the plan
- 2026-12-05T11:29:07Z plucky-violet-falcon: changed notes, summary
- 2026-12-05T11:30:59Z plucky-violet-falcon: changed owner
- 2026-12-05T11:30:59Z plucky-violet-falcon doing → review
- 2026-12-05T11:34:41Z open-teal-toad: changed notes; ticked acceptance criteria
- 2026-12-05T11:34:41Z open-teal-toad review → done
