---
title: Run agent commands with stdin closed so `pi -p` does not hang
status: backlog
created: 2026-12-07
moved_from: TASK-CNE95Y
---

## Description

In tiro, `uv run --no-sync pi -p --no-extensions --model openai-codex/gpt-6.1-terra "Reply with ok"` started from a Claude Code Bash tool hung for over an hour; the same command with `</dev/null` finished in 6s. `chitty cold-read` (src/chitty/run.py, `cold_read`) calls `subprocess.run(argv, ...)` without `stdin=subprocess.DEVNULL`, so a cold read started from an agent shell would hang the same way; check `agent_command` runs too. Fix: pass `stdin=subprocess.DEVNULL` and add a test that the child sees EOF on stdin. Also: the 'not configured' error now gives a good example, so my earlier suggestion about that error is resolved in newer chitty; tiro is on chitty_version 0.10.0.

## Notes

### 2026-12-07T21:40:27Z kind-ochre-toad

Suggestion origin: tiro

## History

- 2026-12-07T21:40:27Z kind-ochre-toad → backlog
- 2026-12-07T21:40:27Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-CNE95Y
