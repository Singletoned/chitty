---
title: Record real-use code coverage (trial)
status: backlog
labels:
  - epic:usage-tracking
created: 2026-12-01
moved_from: TASK-DJPPY5
---

## Description

Decided with the person, 2026-12-01, as a trial: record which lines of Chitty run in real use, to find code that never runs (a candidate for deletion) and code that runs most (the critical code that tests should protect; this can weight `TASK-10167`'s test-utility plot without a hand-kept list).

Switched on by an environment setting named for its effect, for example `CHITTY_RECORD_COVERAGE=<directory>`. Each `chitty` process (CLI or MCP server) then runs under `coverage` and writes its own data file there, using Python's low-overhead `sys.monitoring` core (`COVERAGE_CORE=sysmon`, Python 3.12 or later; this machine has 3.13). `coverage combine` and `coverage report` or `coverage html` then show real-use coverage of `src/chitty`. The global `chitty` is installed from PyPI, so the trial must work for an installed package, not only a checkout.

While planning: measure the slowdown on a few common commands with and without the setting; settle how `coverage` is available to the installed tool (an optional extra or a dependency); and say how long the trial runs and who reviews the result.

Out of scope: sending data off the machine, and per-command logging (`TASK-10171`).

## Notes

### 2026-12-03T19:31:54Z human

Sent back to backlog from planning. Planner's summary:

The ticket asks for a trial that records which lines of Chitty run in real use, using `coverage`. I tried it on an installed `chitty` 0.10.0, and it works without any change to Chitty.
There is a serious problem. Line data is tied to one version of the source, and `src/chitty` had 173 commits on `main` from 26 November to 3 December, so data from a long trial would not add up.
Recording which functions run avoids that, costs about a tenth as much time, and needs no extra package. That changes what you decided on 2026-12-01 (lines), so I stopped to ask.

## History

- 2026-12-01T15:33:26Z plan-loop → to-plan
- 2026-12-01T15:33:29Z plan-loop: renumbered from TASK-DJPPY5
- 2026-12-03T12:43:59Z plan-loop: changed owner
- 2026-12-03T12:43:59Z plan-loop to-plan → planning
- 2026-12-03T19:31:54Z human: changed owner, notes
- 2026-12-03T19:31:54Z human planning → backlog
