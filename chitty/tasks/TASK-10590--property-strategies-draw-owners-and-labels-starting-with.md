---
title: Property strategies draw owners and labels starting with +
status: planning
labels:
  - bug
priority: medium
created: 2026-12-21
moved_from: TASK-RKSJC7
---

## Description

Under TEST_TIER=thorough on main, tests/test_model.py::test_rendered_frontmatter_matches_safe_loader and tests/test_owner_label.py::test_owner_round_trip fail: their strategies exclude only '#' and '@' prefixes, so they draw owner '+' (Frontmatter refuses: 'labels: invalid owner +'), label '+' (invalid label) and label '+0' (stored as '0', so the expected list mismatches). Also reproducible by hand: 'chitty edit TASK-1 --owner +' fails with 'invalid owner +'. Fix: add '+' to the excluded prefixes in those strategies, or decide whether --owner should accept a name starting with '+'. Found while working TASK-10520.

## Notes

### 2026-12-21T20:41:51Z quick-zinc-ibis

Suggestion origin: chitty

## History

- 2026-12-21T20:41:50Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:51Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:49Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:49Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-RKSJC7
- 2026-12-21T21:44:17Z plan-loop to-plan → planning
