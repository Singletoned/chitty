---
title: Log each CLI command and MCP tool call
status: planning
labels:
  - epic:usage-tracking
owner: plan-loop
created: 2026-12-01
moved_from: TASK-YJXGT6
---

## Description

Decided with the person, 2026-12-01: track how Chitty is used over time, so we can see which commands and options are used, how often they fail, and which could be removed. Today only `chitty run` agent sessions are logged: one JSON line per session in `usage_path(project)` (`src/chitty/config.py`, `~/.local/share/chitty/usage/<project>.jsonl`), written by `_record_usage` in `src/chitty/run.py`. No other command is recorded.

Append one JSON line per CLI command and per MCP tool call, on this machine only: time, front end (`cli` or `mcp`), command or tool name, the names of options given (never their values, which hold ticket text), exit status or error, duration, project and actor. Both front ends already wrap every call in one place: `_Group.invoke` in `src/chitty/cli.py` and `_as_tool` in `src/chitty/mcp.py`. Put the recording in a shared module so the two cannot diverge (`AGENTS.md`). While planning, decide on the file (beside the existing session log or a separate one), what happens outside a repository, and whether a failure to write warns, as `_record_usage` does today.

Out of scope: a report over the log (a later ticket, once data exists), and sending data off the machine.

## History

- 2026-12-01T15:33:23Z plan-loop → to-plan
- 2026-12-01T15:33:29Z plan-loop: renumbered from TASK-YJXGT6
- 2026-12-03T12:48:36Z plan-loop: changed owner
- 2026-12-03T12:48:36Z plan-loop to-plan → planning
