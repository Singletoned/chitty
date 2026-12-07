---
title: Let human tickets land `chitty.toml` changes
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-KTP9X7
---

## Description

HUMAN-13 and HUMAN-16 must change `chitty.toml`. `chitty land` on a `hotfix/` branch refuses: 'the branch changes `chitty.toml`; only `chitty init` on the main checkout may change it'. So agents fall back to a manual `git merge --ff-only` on main, skipping land's checks. The refusal makes sense for ticket branches; plan/hotfix branches could be allowed, or the error could say what to do instead.

## Notes

### 2026-12-07T21:40:26Z kind-ochre-toad

Suggestion origin: chitty

### 2026-12-07T22:20:36Z kind-ochre-toad

Merged TASK-GCWS7D (shelfpath) and TASK-S2J5J4 (echonomicon), both 2026-12-07: adding `[plan_commands]` to `chitty.toml` has no route. `plan/` land says `not a ticket file`, `hotfix/` land says only `chitty init` may change it, and `chitty init` cannot add keys. Agents were blocked from committing on `main`, so a person had to do it. Suggested: let `hotfix/` branches change `chitty.toml` after checking it loads with `load_repo_config`, or add a `chitty config set` command, or have the guidance name `chitty.toml` as the one file edited on `main`.

## History

- 2026-12-07T21:40:25Z kind-ochre-toad → backlog
- 2026-12-07T21:40:26Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-KTP9X7
- 2026-12-07T22:20:36Z kind-ochre-toad: changed notes
- 2026-12-07T22:21:04Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:11:22Z plan-loop: changed owner
- 2026-12-07T23:11:22Z plan-loop to-plan → planning
