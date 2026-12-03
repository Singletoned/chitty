---
title: Move tested logic out of `scripts/`
status: planning
labels:
  - epic:TASK-10152
owner: plan-loop
created: 2026-12-03
moved_from: TASK-YF7XWY
---

## Description

The person, 2026-12-03: these tests stay in `make test`, but if something is worth testing it probably should not be in `scripts/`. Decide where the tested logic of each script lives: `mutate.py`, `release.sh`, `release_version.py`, `retro.py`, `test_timings.py`, `tree_hash.sh` and `watch_release.py`. Their tests total about 12 s. For each, move it or say why it stays. Nothing used only to develop Chitty should ship in the `chitty` package without a reason.

Out of scope: `plan_loop.py` (`TASK-10157` moves it into `chitty run`) and worker trials (`TASK-10266` removes them).

## History

- 2026-12-03T15:29:01Z plan-loop → to-plan
- 2026-12-03T15:31:32Z plan-loop: renumbered from TASK-YF7XWY
- 2026-12-03T23:18:52Z plan-loop: changed owner
- 2026-12-03T23:18:52Z plan-loop to-plan → planning
