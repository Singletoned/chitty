---
title: After `TASK-10078`, check a ticket linking two provisional candidates skips both
status: dropped
created: 2026-11-28
---

## Description

Found by a Pi/Terra cold read of `TASK-10078` (2026-11-27) while it was already `doing`. `blocking_link` (`src/chitty/renumbering.py`) returns only the first `parent`/`depends_on` link of a ticket that is in the mapping. If `TASK-10078` turns the guards into collectors that call it once per untouched ticket, a ticket whose `depends_on` names two selected provisional tickets would skip only the first, and the second would still be renumbered with a dangling link. Once `TASK-10078` lands, test: `chitty/other/OTHER-1--x.md` with `depends_on: [TASK-AAAAAA, TASK-BAAAAA]`, both provisional on `main`; bare `chitty renumber` must leave both provisional and report two `not renumbered` lines. Fix by making the helper return every matching link if it fails.

## Notes

Suggestion origin: chitty

## Summary

Already handled: `Repo._blocking_links` in `src/chitty/store.py` calls `blocking_link` in a loop, removing each found link from the mapping, so every linked provisional ticket is reported, not only the first.

## History

- 2026-11-28T13:02:08Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:08Z mellow-pearl-adder: changed notes
- 2026-11-28T13:16:10Z mellow-pearl-adder: changed summary
- 2026-11-28T13:16:10Z mellow-pearl-adder backlog → dropped
