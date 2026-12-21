---
title: '`+` owners and labels: stop two property tests drawing them'
status: to-approve
labels:
  - bug
priority: medium
created: 2026-12-21
moved_from: TASK-RKSJC7
---

## Description

`make thorough` often fails two property tests:

- `tests/test_model.py::test_rendered_frontmatter_matches_safe_loader`
- `tests/test_owner_label.py::test_owner_round_trip`

Both are test bugs. `+` became the short form for keyword labels (`+bug`) in TASK-10524, so Chitty refuses a stored label or owner name that starts with `+`, as it already did for `#` and `@`. The filters in these two tests still exclude only `#` and `@`, so they sometimes draw a name such as `+`, which Chitty refuses, or a label such as `+0`, which it stores as `0`. `make test` misses this because its fixed examples never draw one.

Add `+` to the excluded prefixes in three filters: the owner and label filters in the first test, and the owner filter in the second. Change nothing else about what they draw.

Out of scope: `src/chitty/`. Chitty is right to refuse an owner starting with `+`: it would display as `@+name`, which Chitty cannot read back.

## Acceptance Criteria

- [ ] Both tests pass at a seed where they fail today: `TEST_TIER=thorough uv run pytest -q --hypothesis-seed=2 tests/test_model.py::test_rendered_frontmatter_matches_safe_loader tests/test_owner_label.py::test_owner_round_trip`.

## History

- 2026-12-21T20:41:50Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:51Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:49Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:49Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-RKSJC7
- 2026-12-21T21:44:17Z plan-loop to-plan → planning
- 2026-12-21T21:47:36Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T21:47:40Z plan-loop planning → cold-read
- 2026-12-21T21:47:57Z plan-loop: cold read
- 2026-12-21T21:47:58Z plan-loop cold-read → planning
- 2026-12-21T21:48:07Z plan-loop planning → to-approve
