---
title: Wait for a Chitty write to commit before refusing to land on a dirty `main`
status: dropped
labels:
  - epic:TASK-10154
  - owner:plan-loop
created: 2026-11-19
---

## Description

Landing (`_land_locked` in `src/chitty/run.py`) calls `git.require_clean` on the main checkout and refuses when anything is uncommitted. A Chitty write on `main` (with `autocommit`) writes the file and commits it a moment later, so a landing check that falls in between refuses. Seen 2026-11-19 at 10:39 with `TASK-410`: a planning `chitty add TASK-415` (`81e992f8`) had written its file but not yet committed it, landing failed with `working tree is dirty`, and the runner recorded `error` on a ticket whose review had passed. Split from `TASK-418`, which handles `main` moving during the check. Planning needs to decide how long to wait and how to test it without timing (for example an injected wait function).

## Notes

Superseded 2026-11-19 by `TASK-428`, which serialises writes and landings in the main checkout with a lock instead of waiting for dirt to clear.

## Summary

This ticket asked landing to wait for an in-progress Chitty write to commit
before refusing a dirty `main`. `TASK-428` (done) already fixed this a different
way: one `main_checkout_lock` around every write and around landing's
`require_clean` and fast-forward. The code on `main` confirms this
(`Repo._all_or_nothing` in `src/chitty/store.py` and `_land_locked` in
`src/chitty/run.py`), and so do the tests (`tests/test_main_checkout_lock.py`
and `test_landing_waits_for_main_checkout_write`). Nothing is left to build
here, so drop it.

## History

- 2026-11-19T12:12:29Z quick-ginger-lapwing → backlog
- 2026-11-19T17:49:43Z quick-ginger-lapwing: changed notes
- 2026-11-30T20:29:35Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:17Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:01Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:17:02Z plan-loop: changed owner
- 2026-12-01T23:17:02Z plan-loop to-plan → planning
- 2026-12-02T12:45:13Z human: changed summary
- 2026-12-02T12:45:13Z human planning → dropped
