---
title: Mentioned-ticket check on `edit -s todo` shows stale status from main
status: dropped
created: 2026-11-28
---

## Description

In echonomicon, while planning on a `plan/` worktree, `chitty edit TASK-253 -s todo` printed the tickets it mentions as ``TASK-254 planning Sync subscriptions in `run` before refreshing feeds and before publishing``. That is main's copy (old title, status `planning`), although the worktree copy was already `todo` with a new title. The planner then checks a dependency against stale data. Fix: read mentioned tickets from the current checkout, or label which checkout each one came from.

## Notes

Suggestion origin: echonomicon

## Summary

Duplicate of `TASK-10095`.

## History

- 2026-11-28T13:02:09Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:09Z mellow-pearl-adder: changed notes
- 2026-11-28T13:08:34Z mellow-pearl-adder: changed summary
- 2026-11-28T13:08:34Z mellow-pearl-adder backlog → dropped
- 2026-12-06T13:27:03Z plan-loop: changed description
