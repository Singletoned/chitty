---
title: Off `main`, renumber only the provisional tickets the branch adds
status: planning
created: 2026-11-27
---

## Description

### Why

Decided (the person, 2026-11-26): sequential numbers are for humans, who start dealing with a ticket when it first reaches `main`. So off `main`, bare renumbering should give numbers only to provisional tickets the branch adds.

Today `Repo.renumber_provisional()` (`src/chitty/store.py`), via `_plan_provisional_renumbering(None)`, selects every provisional ticket on disk. Off `main`, a provisional ticket is read from the working tree (`ticket_source`, `src/chitty/ticket_source.py`) but a regular ticket unchanged from `main` is read from `main`, so `_guard_untouched_disk_links` treats it as unwritable. So one provisional ticket already on `main` that a regular ticket links to stops every landing. On 2026-11-26 this put eight reviewed tickets in `error` (`cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on`) and stopped planners' bare `chitty renumber` (`TASK-10074`). It also renumbered tickets that were already `done` on `main` (`TASK-A48DB7` became `TASK-10042`), so their old IDs in notes stopped resolving.

Provisional tickets reach `main` by plan branches landed by hand (`TASK-340`) and stay provisional; that is accepted. Bare `chitty renumber` on `main` still renumbers them all.

### Change

In `_plan_provisional_renumbering`, when `candidates is None`, Git is in use and the current branch is not the configured main branch (detached HEAD included): select a provisional ticket only if `main` has no file for its ID (`self._ref_ticket_files(f"refs/heads/{main}", task_id)` is empty). On `main` and outside Git, selection is unchanged. Explicit candidates (`chitty renumber PATH`) are unchanged. The runner's landing (`_renumber_and_fast_forward` in `src/chitty/run.py`) and bare `chitty renumber` both call `renumber_provisional()`, so both change. Update the bare-`renumber` entry in `docs/plan/cli.md` to say which tickets it renumbers on and off `main`.

`TASK-WPDMDY` (reviewed, not yet landed) also edits `_plan_provisional_renumbering` and adds `renumber_all`, which calls `renumber_provisional()`; whichever lands second resolves the small conflict.

Out of scope: renumbering provisional tickets already on `main` automatically; changing `ticket_source`; the link guards themselves.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:05Z mellow-amber-wren → backlog
- 2026-11-27T08:49:06Z mellow-amber-wren: changed notes
- 2026-11-27T08:49:50Z mellow-amber-wren backlog → planning
- 2026-11-27T08:50:57Z mellow-amber-wren: changed title, description
