---
title: Remove "context" from user-facing text
status: planning
created: 2026-12-21
moved_from: TASK-SK54QR
---

## Description

Contexts were removed by "Remove contexts (parent)" (`TASK-262`): every repository has one `tasks` folder, and `[contexts.*]` settings are ignored. Text that users and agents read still talks about contexts, which suggests a feature that no longer exists. Found on 2026-12-21:

- CLI help: `chitty add` says "Create a task in the default context". `src/chitty/cli.py:993` prints `no tasks: contexts=...`.
- MCP tool descriptions: `src/chitty/mcp.py:235` ("List tasks in every context") and `src/chitty/mcp.py:403` ("Validate task files in every context").
- `README.md:91`: "bare numbers mean the default context".
- Plan docs, about 20 lines: `docs/plan/config.md` (the "Contexts" section), `cli.md`, `dependencies.md`, `ids.md`, `next-action-and-runner.md`, `non-goals.md`, and `task-file.md` (`moved_from`).

Keep the messages that exist to explain the removal, such as the `contexts.toml is ignored` warning and `chitty init`'s `removed {key} (ignored since contexts were removed)`. Where the text means the folders under `chitty/`, say that. The uses of "context" in `src/chitty/roles/work.md` and `review.md` mean the reader's context, so they are not about this feature.

Related: "Rename the internal `Context` class" and "Retire the old `HUMAN-` and `BACKLOG-` ticket folders" (created with this ticket). Text only; no behaviour change.

## History

- 2026-12-21T19:41:10Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T19:41:18Z friendly-violet-yellowhammer: renumbered from TASK-SK54QR
- 2026-12-21T22:48:18Z plan-loop to-plan → planning
