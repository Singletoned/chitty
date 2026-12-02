---
title: Runner runs the full check when the worker made no commits, and keeps no worker log
status: dropped
created: 2026-12-02
---

## Description

In circuitry on 2026-11-29, three tickets in a row (`CIRCUIT-D3RBEC`, `CIRCUIT-EBK6T3`, `CIRCUIT-GJ6M3Y`) went to `error` with "check timed out after 3600 seconds". The branch reflogs show the workers made no commits beyond chitty's own status edits, yet the runner still ran the full `make check` (which hung on `docker compose build` during a temporary OrbStack stall) and spent an hour per ticket on it.

Problems:
1. When the worker branch has no commits other than chitty edits, the runner should skip the check and set `error` with "worker made no changes", plus the worker's exit status.
2. Nothing records what the worker did or why it stopped: `.chitty/` in the worktree has only `check.log`. Keeping the worker's stdout/stderr (or transcript path) in `.chitty/worker.log` would make these errors possible to diagnose.
3. The suggested retry (`chitty run --errors`, a repair agent) doesn't fit a ticket where nothing was done. A clear way to send an error ticket back to `todo` and remove its empty branch/worktree would help.

## Notes

### 2026-12-02T15:48:18Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: already fixed. Commit `812bf68d7` stops runs when work agents stall without commits, and `run.py` keeps a persistent agent log per attempt.

## History

- 2026-12-02T15:48:17Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:18Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:35Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:35Z kind-ebony-gannet backlog → dropped
