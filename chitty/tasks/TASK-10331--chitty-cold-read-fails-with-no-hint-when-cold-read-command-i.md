---
title: '`chitty cold-read` fails with no hint when `cold_read_command` is unset'
status: dropped
created: 2026-12-04
---

## Description

In project tiro (chitty 0.10.0), `chitty guide plan` says to cold-read every ticket, and `chitty cold-read <ID>` exists, but it failed with only 'Error: cold_read_command is not configured'. The error should say how to configure it (the chitty.toml key and an example), or fall back to printing the `chitty guide cold-read <ID>` prompt for the planner to give a fresh agent. `chitty init` could also add a commented `cold_read_command` to chitty.toml, as it does for `agent_command`.

## Notes

### 2026-12-04T20:05:28Z sunny-fawn-kestrel

Suggestion origin: tiro

## Summary

Fixed on main in 2795e1292: the error now gives the `chitty.toml` line and the `chitty guide cold-read` route. tiro ran 0.10.0, which predates it; the next release ships it.

## History

- 2026-12-04T20:05:28Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:28Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:47Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:03:47Z sunny-fawn-kestrel backlog → dropped
