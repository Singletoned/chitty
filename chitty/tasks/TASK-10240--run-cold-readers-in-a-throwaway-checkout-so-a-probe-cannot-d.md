---
title: Run cold readers in a throwaway checkout so a probe cannot dirty real work
status: dropped
created: 2026-12-02
---

## Description

On 2026-11-28 a Haiku cold reader checking whether `chitty init` commits without a clean tree ran its probe inside the planner's `plan/runner-setup` worktree: it appended a line to `AGENTS.md` and set `chitty_version = "0.0.1"` in `chitty.toml`, then could not revert them (the permission classifier refused `git checkout --`). `chitty land` refused until the person approved the revert. `roles/cold-read.md` already says "leave `git status` unchanged" and "probe outside the checkout", so the rule alone did not hold; the planner's doubt invited running a writing command, and the reader's working directory was the real worktree. Prevention: `chitty cold-read` (and the guide's manual recipe) runs the reader in a disposable detached worktree or clone of the branch under a temporary directory, removed afterwards, so any slip touches nothing real.

## Notes

### 2026-12-02T15:48:30Z kind-ebony-gannet

Suggestion origin: chitty

## Summary

Junk: duplicate of TASK-561 (Stop cold readers writing to the checkout they read).

## History

- 2026-12-02T15:48:29Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:30Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:05Z kind-ebony-gannet: changed summary
- 2026-12-02T15:50:05Z kind-ebony-gannet backlog → dropped
