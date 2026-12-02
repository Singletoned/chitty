---
title: Mark agent sessions that chitty starts as automated
status: backlog
created: 2026-12-02
---

## Description

Tools that mine local agent session history (for example `tiro` in `~/src/efficio/tiro`, which will import Claude Code, Codex, Pi and Antigravity sessions for recall and weekly reports) need to tell human-driven sessions apart from sessions chitty starts to work on tickets. The automated ones add little: their outcome is already in git history and the chitty ticket.

Today the only signals are indirect: the session's working directory (`/private/tmp/chitty-task-*`, `.worktrees/task-*`, scratchpad paths) and the absence of human messages. On this machine `~/.pi/agent/sessions` has 3,381 session files, many of them in chitty task directories.

Suggestion: when chitty starts an agent, put a stable marker into the session that ends up in the agent's own session file. Options:
- a first line in the prompt such as `[chitty-run TASK-12 <project>]`, which every agent stores as the first user message (works across Claude Code, Codex, Pi and Antigravity without needing per-tool support);
- an environment variable such as `CHITTY_RUN=<task id>` (only useful where the tool records the environment, which most do not).

The prompt marker is the portable one. Document its exact format so importers can match it, and include the task ID and project so the session can be linked back to the ticket.

## Notes

### 2026-12-02T15:48:32Z kind-ebony-gannet

Suggestion origin: tiro

## History

- 2026-12-02T15:48:32Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:32Z kind-ebony-gannet: changed notes
