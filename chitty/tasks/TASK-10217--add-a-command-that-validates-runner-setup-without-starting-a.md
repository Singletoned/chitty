---
title: Add a command that validates runner setup without starting an agent
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-02
---

## Description

`chitty guide setup` step 4 asks the agent to validate by hand: create a detached worktree, run `setup` and `check` there, remove it. In `~/src/efficio/tiro` my first attempt failed with `make: *** No rule to make target 'install'` because the new Makefile was not committed yet, so the worktree (built from HEAD) lacked it. Chitty could catch that and do the whole step.

Suggestion: a check (for example `chitty run --check-setup`, or part of `chitty check` when `workflow = "runner"`) that:
- refuses if `setup`/`check`/`agent_command` or files they need are uncommitted;
- runs `setup` and `check` in a throwaway detached worktree and removes it;
- verifies the agent command's executable resolves in that worktree;
- warns if `~/.pi/agent/extensions/chitty.ts` exists and the Pi command lacks `--no-extensions` (the guide currently asks agents to inspect this by hand; on this machine the old extension is still there).
This moves a manual checklist into a deterministic command.

## Notes

### 2026-12-02T15:48:18Z kind-ebony-gannet

Suggestion origin: tiro

## History

- 2026-12-02T15:48:18Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:18Z kind-ebony-gannet: changed notes
- 2026-12-02T17:14:25Z kind-ebony-gannet: changed labels
- 2026-12-03T19:43:55Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T20:09:00Z plan-loop: changed owner
- 2026-12-03T20:09:00Z plan-loop to-plan → planning
