---
title: 'Plan commands setup: document `[plan_commands]`'
status: planning
labels:
  - epic:plan-loop
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-PC8N9Z
---

## Description

Setting up `chitty run --mode plan` in a project is not documented where agents look. In sump on 2026-12-17 the user ran `chitty run --loop --mode plan` and got `Error: Missing plan_commands: start, resume`. `chitty guide setup`, `chitty guide` and `chitty run --help` say nothing about `[plan_commands]`; the only guidance is the example in that error, and the only working configuration to copy was chitty's own `chitty.toml` (`claude --model opus --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)' --session-id {session} -p {prompt}` and matching `resume` and `join`). `chitty init` also does not write a commented `[plan_commands]` table, unlike `[agent_commands]`.

Suggested fix: have `chitty init` write a commented `[plan_commands]` example, and add a short "planner" paragraph to `chitty guide setup` naming the three keys and their `{session}`/`{prompt}` placeholders. Cost of the gap: the user hit the error, and an agent had to search other projects' configs to find a working setup.

## Notes

### 2026-12-17T20:20:52Z able-zinc-jay

Suggestion origin: sump

### 2026-12-17T20:22:19Z able-zinc-jay

Sister ticket to TASK-10511, which does the same for cold_read_command.

## History

- 2026-12-17T20:20:52Z able-zinc-jay → backlog
- 2026-12-17T20:20:52Z able-zinc-jay: changed notes
- 2026-12-17T20:22:19Z able-zinc-jay: changed title, labels, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-PC8N9Z
- 2026-12-17T20:30:38Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:18:24Z plan-loop: changed owner
- 2026-12-17T22:18:24Z plan-loop to-plan → planning
