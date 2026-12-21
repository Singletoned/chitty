---
title: '`chitty mr` pushes a copy without chitty files when `push_tickets = false`'
status: planning
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10567
  - TASK-10568
created: 2026-12-19
moved_from: TASK-G334RP
---

## Description

Design: `docs/plan/merge-requests.md`, "Pushing ticket files". With `push_tickets = false`, `chitty mr` pushes a rewritten copy of the target: `chitty/`, `chitty.toml` and the managed block in agent instruction files are removed, and commits that change only those files are dropped. The rewrite must be deterministic (same input commits give the same output IDs; new target commits only add commits), so repeated pushes fast-forward and review comments stay attached. Property test: rewriting twice gives the same IDs, and no output commit touches chitty files. Depends on the `chitty mr` and `push_tickets` tickets in `epic:mr-workflow`.

## History

- 2026-12-19T20:52:51Z witty-umber-adder → to-plan
- 2026-12-19T20:53:02Z witty-umber-adder: changed dependencies
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-G334RP
- 2026-12-21T12:12:01Z plan-loop to-plan → planning
