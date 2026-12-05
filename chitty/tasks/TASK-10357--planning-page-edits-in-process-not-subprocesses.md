---
title: "Planning page: edits in-process, not subprocesses"
status: todo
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

- [ ] Update `tests/test_planning.py::test_edit_arguments` into `test_page_edit`: for each action, generated summaries and owners, `page_edit` returns an `Edit` with the status, owner, summary and note `edit_arguments` gave, and `human=True`.
- [ ] Check: `grep -n subprocess src/chitty/page.py` finds nothing.

## History

- 2026-12-05T08:52:40Z witty-silver-jay → planning
- 2026-12-05T08:53:19Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:26Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:56:10Z witty-silver-jay cold-read → planning
- 2026-12-05T08:56:13Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-QQGXG6
- 2026-12-05T09:58:46Z witty-silver-jay: changed priority
