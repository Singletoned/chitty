---
title: Start every cold read through `chitty run`
status: dropped
labels:
  - epic:TASK-259
depends_on:
  - TASK-272
created: 2026-11-11
---

## Description

- `chitty guide cold-read` (`src/chitty/roles/cold-read.md`) drops the steps `chitty run` now does: creating the worktree, keeping `refs/cold-read/<ID>/<n>`, and removing the worktree. It tells the reader to write `.docs/cold-read/<ID>.md` and commit.
- `chitty guide plan` (`src/chitty/roles/plan.md`): set `-s cold-read`, poll until the ticket is back in `planning`, read the report with `git show cold-read/<id>/<n>:.docs/cold-read/<ID>.md`, then delete the branch once every finding has an outcome. The report is scratch and must never reach `main`.

## Summary

Cold reads now run through chitty cold-read with a configured command (TASK-10079, TASK-10080), not as chitty run jobs. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-11T13:21:10Z vivid-yellowhammer → backlog
- 2026-11-30T19:13:28Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T19:13:28Z sunny-bronze-yellowhammer backlog → dropped
