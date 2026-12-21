---
title: '`chitty mr`: a small agent checks the description before it is used'
status: planning
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10567
created: 2026-12-19
moved_from: TASK-G7BZSK
---

## Description

Design: `docs/plan/merge-requests.md`. The person wants an agent to sanity-check the merge request description drafted by `chitty mr` before it is opened or updated, ideally a small, cheap model. Probably a setting such as `mr_check_command` (like `cold_read_command`) given the draft and ticket list in `{prompt}`, whose output replaces the draft, failing loudly on a non-zero exit or empty output. Depends on the `chitty mr` ticket in `epic:mr-workflow`.

## History

- 2026-12-19T20:52:49Z witty-umber-adder → to-plan
- 2026-12-19T20:53:00Z witty-umber-adder: changed dependencies
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-G7BZSK
- 2026-12-21T12:18:53Z plan-loop to-plan → planning
