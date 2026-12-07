---
title: chitty land refuses plan/ branches that change non-ticket files
status: backlog
created: 2026-12-07
moved_from: TASK-A3JS8X
---

## Description

In project `tiro` (chitty 0.11.0, `main_branch = "teams-ax-poc"`), I created a worktree with `chitty worktree plan transcripts-subfolders`, committed a change to `README.md`, `docs/end-of-week-summary.md` and `src/tiro/cli.py`, then ran `chitty land` in the worktree. It failed with `Error: not a ticket file: README.md` and did not fast-forward.

The project guidance (generated CLAUDE.md section) says: "Outside ticket work, create a worktree with `chitty worktree plan <name>` or `chitty worktree hotfix <name>`, run the checks, then fast-forward `main` (`chitty land` does this for `plan/` and `hotfix/` branches)." So either `land` should accept non-ticket changes on `plan/` branches (running the configured checks), or the guidance should point small non-ticket changes at `hotfix/`, and the error should say so. Cost: a manual `git merge --ff-only` plus worktree cleanup, and some confusion about whether something was wrong.

## Notes

### 2026-12-07T21:40:26Z kind-ochre-toad

Suggestion origin: tiro

## History

- 2026-12-07T21:40:26Z kind-ochre-toad → backlog
- 2026-12-07T21:40:26Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-A3JS8X
