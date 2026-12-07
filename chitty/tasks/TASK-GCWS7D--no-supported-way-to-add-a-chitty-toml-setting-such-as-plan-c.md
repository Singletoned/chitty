---
title: No supported way to add a chitty.toml setting such as plan_commands
status: dropped
created: 2026-12-07
provisional: true
---

## Description

To fix a missing `[plan_commands]` in shelfpath, an agent followed the project rules ("never commit on main; use `chitty worktree hotfix` then `chitty land`"):
- `chitty land` on a `plan/` branch: `Error: not a ticket file: chitty.toml` (fair, but the message could suggest a hotfix branch instead).
- `chitty land` on a `hotfix/` branch: `cannot land hotfix/plan-commands; the branch changes chitty.toml; only chitty init on the main checkout may change it`.
- `chitty init --help` has only `--autocommit` and `--workflow`, so `init` cannot add `plan_commands` (or any other key).

So the error points at a command that cannot do the job, and the only remaining route is a manual commit on main, which the agent's safety layer rightly blocked as overriding the guard. Either give `chitty init` (or a `chitty config set`) a way to add or upgrade such keys, or make the land error say what a human should do (for example: "edit chitty.toml on main and commit it yourself").

Cost: two throwaway worktrees and an unfinished fix that had to go back to the human.

## Notes

### 2026-12-07T22:16:33Z kind-ochre-toad

Suggestion origin: shelfpath

## Summary

Duplicate of TASK-10407.

## History

- 2026-12-07T22:16:32Z kind-ochre-toad → backlog
- 2026-12-07T22:16:33Z kind-ochre-toad: changed notes
- 2026-12-07T22:17:54Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:54Z kind-ochre-toad backlog → dropped
