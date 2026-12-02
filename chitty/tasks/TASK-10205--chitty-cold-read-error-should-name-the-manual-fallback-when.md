---
title: "`chitty cold-read` error should name the manual fallback when no reader is configured"
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

In circuitry, `chitty cold-read CIRCUIT-DGKYE6` printed only "Error: cold_read_command is not configured". The plan guide mentions both `chitty cold-read` and `chitty guide cold-read <ID>`, so an agent can reasonably try the command first. I ran seven in parallel and all failed the same way. The error should say how to configure `cold_read_command` in `chitty.toml`, or point to `chitty guide cold-read <ID>` as the manual route (give its output to a fresh cheap-model agent). Better still, `chitty guide plan` could say which route applies to this project, based on whether `cold_read_command` is set.

## Notes

### 2026-12-02T15:48:12Z kind-ebony-gannet

Suggestion origin: circuitry

## History

- 2026-12-02T15:48:12Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:12Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:14Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:19Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T19:56:39Z plan-loop: changed owner
- 2026-12-02T19:56:39Z plan-loop to-plan → planning
