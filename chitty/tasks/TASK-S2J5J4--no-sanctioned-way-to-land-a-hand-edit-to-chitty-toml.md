---
title: No sanctioned way to land a hand edit to chitty.toml
status: dropped
created: 2026-12-07
provisional: true
---

## Description

Adding `[plan_commands]` to `echonomicon/chitty.toml` (it can't be done with `chitty init`):

- On a `plan/` branch, `chitty land` fails: `Error: not a ticket file: chitty.toml`.
- On a `hotfix/` branch, `chitty land` fails: `the branch changes chitty.toml; only chitty init on the main checkout may change it`.
- `chitty init` does not write `plan_commands`, and refuses to run in a linked worktree.

So the only way left is a hand commit on `main`, which the project's AGENTS/CLAUDE guidance (written by chitty init) forbids ("Never commit your changes on main"). The agent's guardrails then blocked the main commit, and the user had to do it by hand.

Suggest one of: let `hotfix/` branches change `chitty.toml` (validate it parses with `load_repo_config` before landing), add a `chitty config set`-style command, or have the generated guidance name `chitty.toml` as the one file to edit directly on `main`.

## Notes

### 2026-12-07T22:16:33Z kind-ochre-toad

Suggestion origin: echonomicon

## Summary

Duplicate of TASK-10407.

## History

- 2026-12-07T22:16:33Z kind-ochre-toad → backlog
- 2026-12-07T22:16:33Z kind-ochre-toad: changed notes
- 2026-12-07T22:17:57Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:57Z kind-ochre-toad backlog → dropped
