---
title: '`push_tickets = false`: choose at `chitty init` to keep ticket files out of pushes'
status: planning
labels:
  - epic:mr-workflow
  - owner:plan-loop
created: 2026-12-19
moved_from: TASK-T33CGZ
---

## Description

Design: `docs/plan/merge-requests.md`. Some projects will not accept a `chitty/` directory. Add the setting `push_tickets` (default `true`) and a way to choose it when first running `chitty init` (a flag, and the question in any interactive init). This ticket only records and validates the setting; the stripped push is a separate ticket in `epic:mr-workflow`. To settle: `chitty.toml` is required in this mode, since a `[tool.chitty]` table in someone else's `pyproject.toml` cannot be stripped cleanly.

## History

- 2026-12-19T20:52:50Z witty-umber-adder → to-plan
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-T33CGZ
- 2026-12-19T20:56:44Z plan-loop: changed owner
- 2026-12-19T20:56:44Z plan-loop to-plan → planning
