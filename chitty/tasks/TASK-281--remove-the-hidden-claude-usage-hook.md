---
title: Remove the hidden `claude-usage-hook`
status: done
labels:
  - epic:TASK-275
  - quick-win
depends_on:
  - TASK-277
created: 2026-11-11
---

## Description

- After TASK-277 nothing sets `CHITTY_USAGE_FILE`, so `claude-usage-hook` (`src/chitty/cli.py`) and `src/chitty/integrations/claude/usage.py` never write. Delete them and `tests/test_claude_usage.py`, and any doc that mentions them.

## Acceptance Criteria

- [ ] `chitty claude-usage-hook` no longer exists, and `grep -rn CHITTY_USAGE_FILE src tests` finds only the Pi extension, which TASK-279 removes.

## Summary

Removed the hook, `src/chitty/integrations/claude/` and `tests/test_claude_usage.py` (commit 8668494aa). Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-11T13:43:46Z vivid-yellowhammer → backlog
- 2026-11-30T20:31:26Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:10:39Z human: changed summary
- 2026-11-30T22:10:39Z human backlog → done
