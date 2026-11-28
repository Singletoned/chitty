---
title: Make switching a project to the runner workflow one step
status: planning
created: 2026-11-28
---

## Description

Setting up runner mode in sump took several manual steps. The agent had to: copy `workflow = "runner"`, `agent_command`, the models and `[agent_commands]` by hand from another project's `chitty.toml`; then rerun `chitty init` to refresh the managed `AGENTS.md` block. `chitty init` refuses to run in a linked worktree, but it edits `AGENTS.md` uncommitted on `main` even though autocommit is on. The project rule is never to commit on `main`, so the agent had to move the change onto a hotfix branch by hand. Nothing tells you that changing `workflow` needs a new `chitty init`. Prevention: `chitty init --workflow runner` writes the config (with commented defaults for `agent_command` and the models) and the guidance together, committed as one setup change the way `--autocommit` does; and `chitty check` warns when the managed block is stale for the configured workflow.

## Notes

Suggestion origin: sump

## History

- 2026-11-28T13:02:08Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:08Z mellow-pearl-adder: changed notes
- 2026-11-28T21:19:48Z mellow-pearl-adder backlog → planning
