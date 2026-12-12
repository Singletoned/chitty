---
title: 'Agent review owner: never runs'
status: backlog
labels:
  - epic:owner-labels
created: 2026-12-12
moved_from: TASK-YENKG9
---

## Description

`[label_owners.LABEL]` accepts an `[agent_commands]` name for the `review` step (`src/chitty/config.py` near line 558), and entering `review` then sets that owner (`store.py` near line 1645). But `skip_reason` in `src/chitty/selection.py` only lets an agent owner through at `todo` or `doing`, so such a review ticket is held and `chitty run` never reviews it. Decide whether an agent review owner should run the review with that agent, or whether `label_owners` should refuse agent names for `review`. Found while planning TASK-10483.

## History

- 2026-12-12T11:55:24Z plan-loop → backlog
- 2026-12-12T11:55:31Z plan-loop: renumbered from TASK-YENKG9
