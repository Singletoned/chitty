---
title: '`chitty mr`: GitLab remotes through `glab`'
status: planning
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10567
created: 2026-12-20
moved_from: TASK-Q3G3QV
---

## Description

Design: `docs/plan/merge-requests.md`. Split from `TASK-10567`, which adds `chitty mr` for GitHub only and fails for other hosts. Extend it so a remote whose host contains `gitlab` (including self-hosted hosts) uses `glab`: find, open or update the merge request the same way, naming that remote's repository with its host and full nested-group path in every `glab` call. Plan once `TASK-10567` has landed, against its host detection and stub-based tests in `tests/test_mr.py`.

## History

- 2026-12-20T09:43:10Z plan-loop → to-plan
- 2026-12-20T09:43:59Z plan-loop: renumbered from TASK-Q3G3QV
- 2026-12-21T12:23:17Z plan-loop to-plan → planning
