---
title: 'Review of a branchless ticket: do not error'
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-M58K7B
---

## Description

In plinth (2026-12-11), TASK-2 "Apply echonomicon stack with the owner" was an operations ticket: an agent in the main checkout ran `tofu apply` with the owner, so there was no ticket branch or worktree (its only code change landed separately as a hotfix). The worker moved it `doing -> review`. One minute later `chitty run` in review mode picked it up and set it to `error`: "TASK-2 has no branch `task-2` and no worktree." The owner then forced it `error -> done` by hand with the note "FFS".

Cost: an owner interruption and frustration, and the ticket closed with no independent review of its live checks.

Suggested change: let a ticket be marked branchless (for example a `worktree = false` field set at planning, or inferred when no branch exists and the ticket's description says it runs in the main checkout). The runner should review such a ticket against its notes and live evidence only, without rebase or land, and `chitty edit -s review` should warn when a ticket has no branch and is not marked branchless, instead of the runner failing later.

## Notes

### 2026-12-12T11:17:57Z plucky-zinc-wren

Suggestion origin: echonomicon

### 2026-12-12T11:20:16Z plucky-zinc-wren

Triage: TASK-314 blocks a review ticket whose branch was deleted; this is a ticket that never had a branch (an operations ticket worked in the main checkout). Fits with TASK-10478.

## History

- 2026-12-12T11:17:56Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:57Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:16Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:16Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-M58K7B
- 2026-12-12T11:44:30Z plan-loop: changed owner
- 2026-12-12T11:44:30Z plan-loop to-plan → planning
