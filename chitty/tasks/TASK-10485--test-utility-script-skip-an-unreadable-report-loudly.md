---
title: 'Test utility script: skip an unreadable report loudly'
status: planning
labels:
  - epic:TASK-10152
  - owner:plan-loop
priority: low
created: 2026-12-12
moved_from: TASK-ZFWJH6
---

## Description

`.venv/bin/python scripts/test_utility.py` (and so `read_run` in `scripts/test_timings.py`) fails on the whole history when one report is bad: `ValueError: .../test-runs/20261211T092830Z-check-f3b19a591-98068cec119240ef675eb93499661b9adabf60f1.xml: duplicate test ID None.None`. That report has test cases with no `classname`/`name`, probably from an interrupted or collection-error run. One bad file out of 1908 blocks the utility page. Either stop writing such reports, or have the scripts name and skip a report they cannot read (loudly, on stderr) rather than abort. Found while planning `TASK-10274`, 2026-12-12.

## Notes

### 2026-12-12T11:17:56Z plucky-zinc-wren

Suggestion origin: chitty

## History

- 2026-12-12T11:17:55Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:56Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:14Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:14Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZFWJH6
- 2026-12-12T12:17:59Z plan-loop: changed owner
- 2026-12-12T12:17:59Z plan-loop to-plan → planning
