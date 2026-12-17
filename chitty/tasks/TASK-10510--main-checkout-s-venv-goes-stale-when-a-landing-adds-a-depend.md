---
title: Main checkout's `.venv` goes stale when a landing adds a dependency
status: planning
labels:
  - bug
  - epic:TASK-10153
  - owner:plan-loop
priority: high
created: 2026-12-16
moved_from: TASK-FDZ9BK
---

## Description

On 2026-12-12 the runner landed TASK-10472, which added `tomlkit` as a dependency. Afterwards every `.venv/bin/chitty` command in the main checkout crashed with `ModuleNotFoundError: No module named 'tomlkit'` until `make install` was run by hand. AGENTS.md tells agents to use the main checkout's `.venv/bin/chitty`, so a landing that changes dependencies silently breaks every agent and the runner itself. Suggest: after fast-forwarding `main`, run the configured setup in the main checkout when the dependency files (`pyproject.toml`, `uv.lock`) changed, or always.

## Notes

### 2026-12-16T20:54:28Z golden-white-urchin

Suggestion origin: chitty

## History

- 2026-12-16T20:54:26Z golden-white-urchin → backlog
- 2026-12-16T20:54:28Z golden-white-urchin: changed notes
- 2026-12-16T20:58:42Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:58:42Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-FDZ9BK
- 2026-12-17T10:56:27Z plan-loop: changed owner
- 2026-12-17T10:56:27Z plan-loop to-plan → planning
