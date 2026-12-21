---
title: Rename the internal `Context` class
status: planning
created: 2026-12-21
moved_from: TASK-ZDD6QJ
---

## Description

After "Remove contexts (parent)" (`TASK-262`), the `Context` class in `src/chitty/store.py` (line 210) only means "a ticket folder under `chitty/`". It is used about 250 times in `store.py`, 80 times in `run.py`, and in `cli.py`, `check.py`, `config.py`, `mcp.py` and `land.py`, through `Repo.contexts()`, `context()`, `default_context()`, `context_of()` and `discovered_contexts()`. A reader will assume the removed feature still exists.

Rename it to something that says what it is, such as `TicketDir`, with matching method names. This is a pure rename with no behaviour change. Leave alone the code that reads or removes old `[contexts.*]` settings (`_remove_context_settings`, `init_removed_context_keys`, the ignored-key warnings in `check.py`), because its names describe old config.

Recommended on 2026-12-21: low priority. It is a large change for a name only the code sees. If "Retire the old `HUMAN-` and `BACKLOG-` ticket folders" lands first, most of the class may go and this rename becomes much smaller, so the planner should decide the order. Related: "Remove \"context\" from user-facing text".

## History

- 2026-12-21T19:41:11Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T19:41:18Z friendly-violet-yellowhammer: renumbered from TASK-ZDD6QJ
- 2026-12-21T22:51:24Z plan-loop to-plan → planning
