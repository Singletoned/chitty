---
title: Mistyped `chitty run` options start a real run
status: backlog
created: 2026-12-07
moved_from: TASK-QT6X5K
---

## Description

`chitty run` uses `ignore_unknown_options` (src/chitty/cli.py, run command), so a typo or removed option such as `--check-setup` gets passed to the agent and a real run starts. While verifying TASK-10324, a worker ran `chitty run --check-setup` after removing the option. That picked up TASK-10325 and started an agent, which exited 1, and the runner put the ticket back to todo. One possible fix: accept agent arguments only after `--`, and reject unknown options before that.

## Notes

### 2026-12-07T21:40:16Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:15Z kind-ochre-toad → backlog
- 2026-12-07T21:40:16Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-QT6X5K
