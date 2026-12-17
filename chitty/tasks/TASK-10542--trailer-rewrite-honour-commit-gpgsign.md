---
title: 'Trailer rewrite: honour `commit.gpgsign`'
status: todo
labels:
  - bug
created: 2026-12-17
moved_from: TASK-NXWSP7
---

## Description

When Chitty lands a ticket, `add_task_trailers` in `src/chitty/git.py` rewrites the branch commits with `git commit-tree` when any lacks a `Task:` trailer. `git commit-tree` ignores `commit.gpgsign`, so the rewritten commits are unsigned even when the user signs every commit. In this repository, over 1,100 `chitty: edit` commits show `N` from `git log --format=%G?`, and every one sampled carries a `Task:` trailer.

Change: when `git config --bool commit.gpgsign` in the worktree is true, pass `-S` to `git commit-tree`, so Git signs with the user's configured key and format. When it is false or unset, behave as today.

Add no new error handling: if signing fails, the existing `git commit-tree` error stands.

Out of scope: re-signing old commits; other commit paths (`git.commit`, `squash_bookkeeping`, `land.py`) already use `git commit`, which honours the setting.

No property test: this is a call to an external process with no pure core.

## Acceptance Criteria

- [ ] A new test in `tests/test_landing.py` configures SSH signing with a temporary key (`gpg.format ssh`, `user.signingkey`, and `gpg.ssh.allowedSignersFile` listing that key) and runs `add_task_trailers` on a branch it must rewrite. With `commit.gpgsign true`, every rewritten commit shows `G` from `git log --format=%G?`; with it unset or `false`, every one shows `N`.
- [ ] Regression tests: `tests/test_landing.py::test_landing_adds_trailers_and_preserves_commit_data` and `tests/test_landing.py::test_add_task_trailers_noop_and_merge_rejection` pass.

## History

- 2026-12-17T20:21:02Z able-zinc-jay → backlog
- 2026-12-17T20:21:02Z able-zinc-jay: changed notes
- 2026-12-17T20:22:22Z able-zinc-jay: changed labels
- 2026-12-17T20:22:31Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-NXWSP7
- 2026-12-17T20:29:56Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:29:39Z plan-loop: changed owner
- 2026-12-17T21:29:39Z plan-loop to-plan → planning
- 2026-12-17T21:34:29Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T21:34:40Z plan-loop planning → cold-read
- 2026-12-17T21:35:09Z plan-loop: cold read
- 2026-12-17T21:35:15Z plan-loop cold-read → planning
- 2026-12-17T21:35:28Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:35:37Z plan-loop planning → cold-read
- 2026-12-17T21:36:02Z plan-loop: cold read
- 2026-12-17T21:36:07Z plan-loop cold-read → planning
- 2026-12-17T21:36:19Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:36:31Z plan-loop planning → cold-read
- 2026-12-17T21:36:56Z plan-loop: cold read
- 2026-12-17T21:37:00Z plan-loop cold-read → planning
- 2026-12-17T21:37:09Z plan-loop: changed acceptance criteria
- 2026-12-17T21:37:12Z plan-loop planning → cold-read
- 2026-12-17T21:37:29Z plan-loop: cold read
- 2026-12-17T21:37:30Z plan-loop cold-read → planning
- 2026-12-17T21:37:33Z plan-loop planning → to-approve
- 2026-12-17T21:37:50Z plan-loop: changed owner
- 2026-12-17T23:14:24Z human to-approve → todo
