---
title: 'Commit signing: honour `commit.gpgsign`'
status: planning
labels:
  - bug
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-NXWSP7
---

## Description

`git commit-tree` ignores `commit.gpgsign`, so commits Chitty builds with it are unsigned even when the user signs every commit. In this repository, 1,994 `chitty: edit` commits from Nov–Dec 2026 are unsigned (`git log --format=%G?` shows `N`), while normal commits are signed. The call is in `src/chitty/git.py` (around line 286). Fix: pass `-S` when `git config --bool commit.gpgsign` is true (and `--no-gpg-sign` otherwise), or create these commits with `git commit`, so they follow the user's signing setting. Test: in a temp repo with SSH signing configured to a temporary key, a commit Chitty makes this way shows `G` from `git log --format=%G?`.

## Notes

### 2026-12-17T20:21:02Z able-zinc-jay

Suggestion origin: chitty

## History

- 2026-12-17T20:21:02Z able-zinc-jay → backlog
- 2026-12-17T20:21:02Z able-zinc-jay: changed notes
- 2026-12-17T20:22:22Z able-zinc-jay: changed labels
- 2026-12-17T20:22:31Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-NXWSP7
- 2026-12-17T20:29:56Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:29:39Z plan-loop: changed owner
- 2026-12-17T21:29:39Z plan-loop to-plan → planning
