---
title: Set `cold_read_command` for this repository
status: done
labels:
  - epic:cold-read-route
  - owner:human
created: 2026-12-05
moved_from: TASK-T443YW
---

## Description

The person decided (planning `TASK-10214`) that `chitty cold-read <ID>` becomes the only way to start a cold reader. This repository does not set `cold_read_command` in `chitty.toml`, so planners here start the Haiku `cold-reader` agent (`.claude/agents/cold-reader.md`) by hand.

Choose a `cold_read_command` for this repository and set it in `chitty.toml`, for example a Claude call on Haiku with read-only tools, or the Pi and Terra command in the `AGENTS.md` trial note. Then run one real cold read with it. `AGENTS.md` forbids editing `chitty.toml` on a ticket branch, so do this in the main checkout or on a `hotfix/` branch. It needs a real agent session, so a person (or a session they start) does it.

Out of scope: removing the hand-started route from guides and docs (a separate ticket that waits on this one).

## Summary

Set `cold_read_command` in `chitty.toml` (Pi with Terra on the Ed account, so planner and reader are different models); a real `chitty cold-read TASK-10444` ran through it on 2026-12-07 in 31 seconds and returned useful findings.

## History

- 2026-12-05T23:58:28Z plan-loop → to-plan
- 2026-12-06T00:00:58Z plan-loop: renumbered from TASK-T443YW
- 2026-12-07T23:27:49Z human: changed summary
- 2026-12-07T23:27:49Z human to-plan → done
