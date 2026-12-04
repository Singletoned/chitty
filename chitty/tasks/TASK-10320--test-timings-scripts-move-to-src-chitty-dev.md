---
title: 'Test timings scripts: move to `src/chitty_dev/`'
status: backlog
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10287
  - TASK-10167
created: 2026-12-03
moved_from: TASK-FNAC7Z
---

## Description

Move `scripts/test_timings.py` and `scripts/test_utility.py` into `src/chitty_dev/` (see `TASK-10287`), so tests and `test_utility` import them normally. Waits on `TASK-10167`, the last ticket that edits both. Update `scripts/README.md` and `docs/plan/pipeline-and-feedback.md`, which give the command to run.

## History

- 2026-12-03T23:21:24Z plan-loop → backlog
- 2026-12-03T23:23:18Z plan-loop: renumbered from TASK-FNAC7Z
