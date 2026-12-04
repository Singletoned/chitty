---
title: Runner error retry line says repair always ends in `review`
status: dropped
created: 2026-11-28
---

## Description

Found by a Pi/Terra cold read of `TASK-10077` (2026-11-27), after it was already `done`. `ERROR_RETRY` in `src/chitty/run.py` says `` Retry: fix the cause, then `chitty run --errors` repairs it and sets it to `review`. `` But the repair role (`src/chitty/roles/repair.md`) can also set the ticket to `blocked` when a human decision is needed or the branch cannot be recovered. Reword to say the command starts a repair agent, which returns the ticket to `review` or blocks it with a reason. Small enough for a hotfix; update the literal string in `tests/test_property_runner_error_note.py`.

## Notes

Suggestion origin: chitty

## Summary

Fixed directly on a hotfix branch (`9edd329c7` on `main`), so no ticket work is needed.

## History

- 2026-11-28T13:02:02Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:02Z mellow-pearl-adder: changed notes
- 2026-11-28T13:14:01Z mellow-pearl-adder: changed summary
- 2026-11-28T13:14:01Z mellow-pearl-adder backlog → dropped
