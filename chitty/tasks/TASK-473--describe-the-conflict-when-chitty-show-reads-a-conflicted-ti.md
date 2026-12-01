---
title: Describe the conflict when `chitty show` reads a conflicted ticket
status: planning
labels:
  - epic:TASK-376
owner: plan-loop
depends_on:
  - TASK-378
created: 2026-11-20
---

## Description

Owner decision 2026-11-20: once `TASK-378` lands, `chitty show` of a ticket whose source cannot be chosen fails naming the refs. It could instead show what the conflict is: which refs are involved (diverged local and remote branches, or the ticket branch and `main`), and how the copies differ, so a person or agent can resolve it without digging in Git. Writes to a conflicted ticket stay refused. Plan once `TASK-378` lands: the output format, the exit code, and whether to print both copies or a diff.

## History

- 2026-11-20T11:10:14Z lively-bronze-crane → backlog
- 2026-12-01T16:41:09Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:48:25Z plan-loop: changed owner
- 2026-12-01T23:48:25Z plan-loop to-plan → planning
