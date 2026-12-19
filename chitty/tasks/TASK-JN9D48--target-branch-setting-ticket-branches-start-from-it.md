---
title: '`target_branch` setting: ticket branches start from it'
status: dropped
labels:
  - epic:mr-workflow
  - needs-minor
created: 2026-12-19
provisional: true
---

## Description

In other people's repositories, work reaches `main` through a merge request: reviewed tickets collect on a feature branch, which is pushed and merged by someone else. Design: `docs/plan/merge-requests.md`.

Add an optional repository setting `target_branch`. When it is set and differs from `main_branch`, ticket branches are built on the target instead of `main_branch`: the runner and `chitty worktree task` create new ticket branches from it, and the rebases before a work session and before a review rebase onto it. When absent, or equal to `main_branch`, behaviour is unchanged.

- Config loading rejects a value for which `git check-ref-format refs/heads/<value>` fails, with a clear error. No shorthand such as `@{-1}`.
- If the target does not exist when a ticket branch is created, create it from `main_branch` and print `created target branch <name> from <main_branch>` on stderr. An existing target is never recreated.
- Tickets are still read and written on `main_branch`, and the target may predate the ticket. When a new ticket branch is created from the target, commit the ticket's file as it is on `main_branch` onto the branch before claiming, so the claim and later edits happen on a branch holding the ticket.
- `main_branch` keeps its other jobs: ticket numbering, and where `plan/` and `hotfix/` worktrees start and land.
- Document the setting in `docs/plan/config.md` and the generated config comments.

Out of scope, each a separate ticket in `epic:mr-workflow`: landing on the target; a per-ticket `target` field; copying landed state back to `main_branch`; pushing or opening merge requests.

## Acceptance Criteria

- [ ] With `target_branch = "feature/x"`, `feature/x` holding a commit `main_branch` lacks, and a ticket added on `main_branch` after `feature/x` was cut, `chitty worktree task <ID>` creates a branch whose history contains `feature/x`'s commit and whose ticket file matches `main_branch`'s copy. A new test in `tests/test_target_branch.py` shows it.
- [ ] Under the same setup, a runner work session and the runner's review preparation each rebase an existing ticket branch onto `feature/x` after `feature/x` advances. Tests in `tests/test_target_branch.py` show both.
- [ ] When `feature/x` does not exist, creating a ticket branch creates it from `main_branch` and prints the `created target branch` message; a second ticket branch reuses it. A test in `tests/test_target_branch.py` shows it.
- [ ] A property test in `tests/test_target_branch.py` shows names `git check-ref-format refs/heads/<name>` accepts load unchanged and names it rejects fail at config load.
- [ ] With `target_branch` absent or equal to `main_branch`, ticket branches start from `main_branch` as before. A test in `tests/test_target_branch.py` shows it. Regression tests: `tests/test_rebase_work_worktree.py` and `tests/test_review_worktree.py` pass unchanged.

## Summary

Superseded: the person chose that the target branch takes over everything `main_branch` does (design 5B, `docs/plan/merge-requests.md`), so ticket branches need no separate target.

## History

- 2026-12-19T19:05:39Z witty-umber-adder → cold-read
- 2026-12-19T19:06:12Z witty-umber-adder: cold read
- 2026-12-19T19:06:13Z witty-umber-adder cold-read → planning
- 2026-12-19T20:46:28Z witty-umber-adder: changed summary
- 2026-12-19T20:46:28Z witty-umber-adder planning → dropped
