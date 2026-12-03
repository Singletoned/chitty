---
title: Show possible duplicate tickets for each suggestion in `chitty inbox`
status: planning
labels:
  - epic:TASK-635
owner: plan-loop
created: 2026-11-23
---

## Description

For each waiting suggestion, `chitty inbox` (and `--json`) lists existing tickets, including `done` and archived ones, whose titles are similar, so a triager sees likely duplicates without searching. Use a deterministic, explainable similarity in a pure function (for example shared significant words after lower-casing and dropping stop words, above a threshold kept as a module constant), with property tests. `--pull` prints the same hints next to each new ID. No new options.

## History

- 2026-11-23T10:41:19Z witty-russet-gannet → backlog
- 2026-12-01T16:42:03Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T23:19:19Z plan-loop: changed owner
- 2026-12-02T23:19:19Z plan-loop to-plan → planning
- 2026-12-02T23:19:43Z plan-loop: changed owner
- 2026-12-02T23:19:43Z plan-loop planning → to-plan
- 2026-12-03T07:40:29Z plan-loop: changed owner
- 2026-12-03T07:40:29Z plan-loop to-plan → planning
