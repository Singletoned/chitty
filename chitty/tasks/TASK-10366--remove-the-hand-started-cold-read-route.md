---
title: Remove the hand-started cold-read route
status: planning
labels:
  - epic:cold-read-route
owner: plan-loop
depends_on:
  - TASK-10367
created: 2026-12-05
moved_from: TASK-PQ8AB7
---

## Description

The person decided (planning `TASK-10214`) that `chitty cold-read <ID>` becomes the only way to start a cold reader, so every read is recorded on the ticket. Remove the hand-started route:

- `src/chitty/roles/plan.md`: the line "Run `chitty cold-read <ID> "<doubts>"` if `cold_read_command` is set; else start a fresh cheap-model reader with `chitty guide cold-read <ID>` ..." becomes just "Run `chitty cold-read <ID> "<doubts>"`."
- `cold_read` in `src/chitty/run.py`: the error for a missing `cold_read_command` (`TASK-10205`) keeps the setup example but drops the manual route. Update `tests/test_cold_read_command.py::test_unconfigured_error_names_both_routes`.
- This repository: `docs/plan/pipeline-and-feedback.md` (the Cold read section on the Haiku `cold-reader` agent), the cold-read trial note in `AGENTS.md`, and `.claude/agents/cold-reader.md` (delete it).

Out of scope: `chitty guide cold-read <ID>` itself, which `chitty cold-read` uses to build the reader's prompt.

## History

- 2026-12-05T23:58:39Z plan-loop → to-plan
- 2026-12-06T00:00:58Z plan-loop: renumbered from TASK-PQ8AB7
- 2026-12-06T13:35:34Z plan-loop: changed owner
- 2026-12-06T13:35:34Z plan-loop to-plan → planning
