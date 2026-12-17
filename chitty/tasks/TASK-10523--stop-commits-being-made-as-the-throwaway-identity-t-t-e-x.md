---
title: Stop commits being made as the throwaway identity T <t@e.x>
status: to-plan
labels:
  - bug
  - owner:human
priority: high
created: 2026-12-16
moved_from: TASK-Z2NBXJ
---

## Description

### What happened

The chitty checkout's own `.git/config` sets `user.name = T` and
`user.email = t@e.x`, overriding the owner's global identity
(`~/.config/git/config`). Since the first such commit (`3f79e0353`,
2026-11-21 09:12 UTC, "chitty: add TASK-503 ...") every commit in the repo,
5,696 of them including runner commits such as "chitty: edit" and "chitty: land",
is attributed to "T <t@e.x>". The last commit as the owner was `cbc9fedd6`
(2026-11-20).

`t@e.x` appears nowhere in the current source or its history (`git log -S`),
so the setting most likely came from a test or ad hoc command that ran
`git config user.email ...` without `--global`, against the real repository
instead of a temporary one. Typical causes: an exported `GIT_DIR` /
`GIT_WORK_TREE` (as inside a git hook or some worktree setups) that makes
`git -C <tmp> config` write to the outer repository, or a fixture whose
repository path fell back to the current directory.
Current tests do write identity with plain `git config` in temp repos
(e.g. `tests/test_cross_project_dependencies.py:20`,
`tests/test_ticket_reads.py:15`, `tests/test_git_saved_work.py:23`).

### Fix

1. Remove the override: `git config --unset user.name` and
   `git config --unset user.email` in the main checkout. Do not rewrite
   history.
2. In tests, set identity through the environment instead of
   `git config`: `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME`,
   `GIT_COMMITTER_EMAIL`, and clear `GIT_DIR`, `GIT_WORK_TREE` and
   `GIT_INDEX_FILE` for every git subprocess the tests run (one shared
   helper or conftest fixture). Then a test cannot write any config to a
   real repository.

### Prevent

- A test-session guard (conftest) that records the real repository's
  `.git/config` before the run and fails the session if it changed.
- Chitty itself (for example in `chitty worktree`, `land` or the runner)
  refuses to commit, or warns loudly, when the repository's local config
  sets an identity different from the global one and the address is not a
  real one, so a leaked fixture identity is caught on the next commit
  rather than after thousands.

## Notes

### 2026-12-16T20:54:58Z golden-white-urchin

Suggestion origin: echonomicon

### 2026-12-17T10:16:43Z golden-white-urchin

The person wants a dedicated session to discuss this before planning (2026-12-17). It will probably split into tickets answering: how it happened (which command wrote `user.name = T` / `user.email = t@e.x` into the main checkout's `.git/config` on 2026-11-21); how to fix it; why nobody noticed an obviously wrong name for 5,000+ commits; and how to reduce the risk of it happening again. Do not unset the local config until the cause is found: it is evidence. Decided with the person: investigate first.

### 2026-12-17T14:51:53Z calm-dusky-vole

Investigation (2026-12-17). Cause: Claude Code session `d0f46741` (planning TASK-378), 2026-11-21. At 09:01:16 UTC its unguarded scratch script (`setup()`: `rm -rf; mkdir -p; cd <scratch>; git init; git config user.email t@e.x; git config user.name T`, no `set -e`, no top-level check) ran with the shell still in `.worktrees/spike-378`, so `git config` wrote the shared main `.git/config`. It also made junk branches `task-1` and `feature`. At 09:04 the agent saw the stray paths, checked only branches and commits, declared main "untouched" and never checked config. First `T` commit: its spike `ab2ac7bfe` at 09:06:35. Not caused by tests (they use `test@example.com`) or `GIT_DIR` (none set). `t@e.x` is an agent habit in ad hoc scratch repos across about 20 sessions. Unnoticed because every Claude Code session shows `Git user: T` in its context and no agent flagged it; one session at 12:05 copied it deliberately with `git -c`.

Decided with the person: unset the local identity and rewrite history to the owner's identity; no Chitty identity guard for now (see if it recurs); no conftest guard (tests were not the cause); add agent guidance for scratch repos (identity via env or `git -c`, `set -eu`, check `git rev-parse --show-toplevel`, include `.git/config` in damage checks). Commits are already SSH-signed; signing did not prevent this.

## History

- 2026-12-16T20:54:57Z golden-white-urchin → backlog
- 2026-12-16T20:54:58Z golden-white-urchin: changed notes
- 2026-12-16T20:58:34Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:58:34Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-Z2NBXJ
- 2026-12-17T10:16:43Z golden-white-urchin: changed owner, notes
- 2026-12-17T14:51:53Z calm-dusky-vole: changed notes
