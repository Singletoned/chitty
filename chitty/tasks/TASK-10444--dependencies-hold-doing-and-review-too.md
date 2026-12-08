---
title: 'Dependencies: hold `doing` and `review` too'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-XRF3KS
---

## Description

The runner checks dependencies only for `todo` tickets: `skip_reason` in `src/chitty/selection.py` returns before `dependency_marker` for any other status, and the run-time check in `src/chitty/store.py` (`cannot run <ID>: it has unfinished dependencies`) applies only when the status is `todo`. `docs/plan/next-action-and-runner.md` states the rule: "`doing` and `review` ignore dependencies". This is safe only while a ticket can start just once its dependencies are done. A dependency added after work starts, or a dependency reopened, lets the runner work or review a ticket whose dependency is unfinished. The person questioned this rule on 2026-12-07.

Decide whether `doing` and `review` tickets should also wait on unfinished dependencies, and if so change both checks and the doc. `TASK-10405` (eventual queue) copies the current rule and would follow the change.

## Notes

### 2026-12-07T23:27:45Z kind-ochre-toad

A cold read on 2026-12-07 found a third gate: `src/chitty/store.py` (around line 3332) loads dependency facts only for `todo` tickets, so changing `skip_reason` alone would not be enough. If the rule changes, `TASK-10405` (eventual queue) must change with it.

## History

- 2026-12-07T23:22:09Z kind-ochre-toad → to-plan
- 2026-12-07T23:22:12Z kind-ochre-toad: renumbered from TASK-XRF3KS
- 2026-12-07T23:27:02Z kind-ochre-toad to-plan → planning
- 2026-12-07T23:27:06Z kind-ochre-toad planning → cold-read
- 2026-12-07T23:27:30Z kind-ochre-toad: cold read
- 2026-12-07T23:27:34Z kind-ochre-toad cold-read → planning
- 2026-12-07T23:27:45Z kind-ochre-toad: changed notes
- 2026-12-07T23:27:45Z kind-ochre-toad planning → to-plan
- 2026-12-08T00:20:04Z plan-loop: changed owner
- 2026-12-08T00:20:04Z plan-loop to-plan → planning
