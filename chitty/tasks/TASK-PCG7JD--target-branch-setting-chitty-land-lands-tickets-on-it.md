---
title: '`target_branch` setting: `chitty land` lands tickets on it'
status: dropped
labels:
  - epic:mr-workflow
  - needs-minor
created: 2026-12-19
provisional: true
---

## Description

In other people's repositories, work reaches `main` through a merge request. The person collects reviewed tickets on a feature branch, pushes it, and someone else merges it. Today a ticket branch lands by rebasing onto `main_branch` and fast-forwarding it. Design: `docs/plan/merge-requests.md`.

Add an optional repository setting `target_branch`. When it is set and differs from `main_branch`, landing a ticket branch (by `chitty land` or the runner, ticket-only branches included) uses the target wherever it uses `main_branch` today: the rebase, every comparison against a base (ticket-only routing, config, managed block, `protected_paths`, task trailers, bookkeeping squash) and the fast-forward. The only exception is the main checkout's own checks (on `main_branch`, clean). When absent, or equal to `main_branch`, behaviour is unchanged.

- Config loading rejects a value for which `git check-ref-format refs/heads/<value>` fails, with a clear error. No shorthand such as `@{-1}`.
- If the target does not exist, landing creates it from `main_branch` and prints `created target branch <name> from <main_branch>` on stderr. An existing target is never recreated.
- If a distinct target is checked out in any worktree, landing refuses with a message naming that worktree, because moving a checked-out ref leaves its checkout inconsistent. The ref does not change.
- Commits on `main_branch` that the target lacks may come across with a ticket (a ticket branch may start from `main_branch`). That is fine: they are upstream code or ticket bookkeeping.
- Until the ticket that copies landed state to `main_branch` is done, `main_branch` shows a ticket landed on a target as still in review; this is expected.
- `main_branch` keeps its other jobs: ticket numbering, where tickets are read and written, and where `plan/` and `hotfix/` branches land.
- Document the setting in `docs/plan/config.md` and the generated config comments.

Out of scope, each a separate ticket in `epic:mr-workflow`: runner worktree creation and rebases before work or review; a per-ticket `target` field; copying the landed ticket's state to `main_branch`; pushing or opening merge requests.

## Acceptance Criteria

- [ ] With `target_branch = "feature/x"`, and both `feature/x` and `main_branch` holding commits the other lacks, landing a reviewed code ticket, a ticket-only branch, and a runner landing of a passed review each fast-forward `feature/x`. A property test in `tests/test_target_branch.py`, varying commits on the target, on `main_branch` and on the ticket, shows every earlier `feature/x` commit stays in its history unchanged, the ticket's changes are present, and `main_branch` does not move. A separate example test covers each of the three routes.
- [ ] A `hotfix/` branch landed with `target_branch` set still moves `main_branch`. A test in `tests/test_target_branch.py` shows it.
- [ ] A `protected_paths` file, the chitty config and the managed block changed only on `feature/x` do not block landing, while the ticket changing a protected file relative to `feature/x` does. Tests in `tests/test_target_branch.py` show each.
- [ ] Creating a missing target with its message, reusing it on a second landing, and refusing a target checked out in another worktree (ref unchanged) are each shown by a test in `tests/test_target_branch.py`. A property test there shows names `git check-ref-format refs/heads/<name>` accepts load unchanged and names it rejects fail at config load.
- [ ] With `target_branch` equal to `main_branch`, landing behaves as without it (no checked-out refusal). A test in `tests/test_target_branch.py` shows it. Regression tests: `tests/test_land.py` and `tests/test_landing.py` pass unchanged.

## Summary

Superseded: the person chose that the target branch takes over everything `main_branch` does (design 5B, `docs/plan/merge-requests.md`), so ticket branches need no separate target.

## History

- 2026-12-19T18:58:36Z witty-umber-adder → cold-read
- 2026-12-19T18:58:41Z witty-umber-adder: changed notes
- 2026-12-19T18:59:10Z witty-umber-adder: cold read
- 2026-12-19T18:59:11Z witty-umber-adder cold-read → planning
- 2026-12-19T18:59:24Z witty-umber-adder: replaced notes; changed title, description, acceptance criteria
- 2026-12-19T18:59:26Z witty-umber-adder planning → cold-read
- 2026-12-19T18:59:42Z witty-umber-adder: cold read
- 2026-12-19T18:59:43Z witty-umber-adder cold-read → planning
- 2026-12-19T19:00:00Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:00:01Z witty-umber-adder planning → cold-read
- 2026-12-19T19:00:22Z witty-umber-adder: cold read
- 2026-12-19T19:00:23Z witty-umber-adder cold-read → planning
- 2026-12-19T19:00:42Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:00:43Z witty-umber-adder planning → cold-read
- 2026-12-19T19:01:03Z witty-umber-adder: cold read
- 2026-12-19T19:01:04Z witty-umber-adder cold-read → planning
- 2026-12-19T19:01:16Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:01:17Z witty-umber-adder planning → cold-read
- 2026-12-19T19:01:39Z witty-umber-adder: cold read
- 2026-12-19T19:01:40Z witty-umber-adder cold-read → planning
- 2026-12-19T19:01:56Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:01:57Z witty-umber-adder planning → cold-read
- 2026-12-19T19:02:19Z witty-umber-adder: cold read
- 2026-12-19T19:02:20Z witty-umber-adder cold-read → planning
- 2026-12-19T19:02:34Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:02:36Z witty-umber-adder planning → cold-read
- 2026-12-19T19:02:58Z witty-umber-adder: cold read
- 2026-12-19T19:02:59Z witty-umber-adder cold-read → planning
- 2026-12-19T19:03:08Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:03:09Z witty-umber-adder planning → cold-read
- 2026-12-19T19:03:38Z witty-umber-adder: cold read
- 2026-12-19T19:03:39Z witty-umber-adder cold-read → planning
- 2026-12-19T19:03:54Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:03:55Z witty-umber-adder planning → cold-read
- 2026-12-19T19:04:21Z witty-umber-adder: cold read
- 2026-12-19T19:04:21Z witty-umber-adder cold-read → planning
- 2026-12-19T19:04:35Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T19:04:36Z witty-umber-adder planning → cold-read
- 2026-12-19T19:05:03Z witty-umber-adder: cold read
- 2026-12-19T19:05:04Z witty-umber-adder cold-read → planning
- 2026-12-19T20:46:29Z witty-umber-adder: changed summary
- 2026-12-19T20:46:29Z witty-umber-adder planning → dropped
