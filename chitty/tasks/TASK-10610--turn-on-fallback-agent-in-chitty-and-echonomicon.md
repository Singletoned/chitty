---
title: Turn on `fallback_agent` in chitty and echonomicon
status: backlog
labels:
  - epic:agent-refusals
depends_on:
  - TASK-10585
created: 2026-12-21
moved_from: TASK-N4W4KN
---

## Description

TASK-10585 adds an optional `fallback_agent` setting, which does nothing until a repository sets it. A ticket branch may not change `chitty.toml`, so make the change in each main checkout after a release includes it.

- chitty: add `fallback_agent = "claude"`; the `claude` entry already exists in `[agent_commands]`.
- echonomicon, where the refusal happened: `[agent_commands]` is empty, so it needs a `claude` entry as well. Send it with `chitty suggest echonomicon`.

## History

- 2026-12-21T22:29:10Z plan-loop → backlog
- 2026-12-21T22:29:13Z plan-loop: renumbered from TASK-N4W4KN
