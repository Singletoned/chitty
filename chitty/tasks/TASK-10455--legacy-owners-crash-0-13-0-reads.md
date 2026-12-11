---
title: Legacy `@` owners crash 0.13.0 reads
status: done
labels:
  - blocks-release
priority: first
difficulty: low
created: 2026-12-11
moved_from: TASK-MY2BFD
---

## Description

Since 0.13.0 (commit `7321b987d`), `Frontmatter` in `src/chitty/model.py` refuses an owner label that starts with `@` or `#`. Chitty 0.12.0 wrote and accepted legacy `owner:` keys such as `owner: "@antigravity"`. `owner_to_label` in `src/chitty/store.py` copies the legacy value as-is into `owner:@antigravity`, so validation raises `invalid owner '@antigravity'`. In circuitry every `chitty list` now crashes, on about 55 files per branch.

Fix: in `owner_to_label`, strip one leading `@` from the legacy owner before building the label, matching the `@name` input short form (`parse_label`). A legacy owner that is exactly `@` raises `ChittyError` instead of being dropped. Its callers (branch reads in `store.py`, and `chitty fix` in `check.py`) then work unchanged.

Out of scope: a leading `#`; a legacy `owner` key next to an existing `owner:` label; a file with both legacy `owner` and legacy `parent` keys; naming the file when `owner_to_label` validation fails.

## Acceptance Criteria

- [x] Extend the Hypothesis property test `tests/test_owner_label.py::test_owner_to_label_adds_no_blank_lines` with a generated flag that writes the legacy owner as `"@<owner>"`; the migrated labels must still equal `[*labels, f"owner:{owner}"]`.
- [x] New test `tests/test_owner_label.py::test_legacy_at_owner_on_another_branch`, built like `test_legacy_owner_on_another_branch` with `owner: "@agent"`: `chitty list --all` exits 0 and `chitty show TASK-1 --json` gives owner `agent`.
- [x] New test `tests/test_owner_label.py::test_legacy_at_owner_fix`: with a working-tree ticket holding `owner: "@agent"`, `chitty fix` leaves no `owner:` key and label `owner:agent`.
- [x] New test `tests/test_owner_label.py::test_owner_to_label_refuses_bare_at`: `owner_to_label` on a file with `owner: "@"` raises `ChittyError`.

## Plan

Add failing property and integration regressions for legacy at-prefixed owners and bare at, then strip one prefix during migration and reject a bare prefix. Run formatting, checks and tests, commit, and hand off for review.

## Notes

### 2026-12-11T09:40:54Z zesty-russet-adder

Before the fix, all four targeted regressions failed: at-prefixed values raised validation errors, and bare at raised a validation error rather than ChittyError.

### 2026-12-11T09:51:31Z lively-umber-quail

Reviewed: make check and make test passed (1884 tests). Applied the test diff to the merge base and ran the four targeted tests with PYTHONPATH pointing to its src; all four failed before the fix.
1: pass - property test passes now; baseline failed with invalid owner '@0'.
2: pass - branch-read test passes now; baseline list failed with invalid owner '@agent'.
3: pass - fix test passes now; baseline fix failed with invalid owner '@agent'.
4: pass - bare-at test passes now; baseline raised ValidationError instead of ChittyError.

## Summary

Legacy at-prefixed owners migrate to owner labels on branch reads and fix; bare at raises ChittyError. Added property and integration regressions. make check and make test pass.

## History

- 2026-12-11T09:31:57Z youthful-russet-wren → backlog
- 2026-12-11T09:31:57Z youthful-russet-wren: changed notes
- 2026-12-11T09:32:31Z youthful-russet-wren: replaced notes; changed title, labels, priority, difficulty, description, acceptance criteria
- 2026-12-11T09:32:39Z youthful-russet-wren backlog → planning
- 2026-12-11T09:32:43Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:33:16Z youthful-russet-wren: cold read
- 2026-12-11T09:33:19Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:33:31Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T09:33:34Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:33:58Z youthful-russet-wren: cold read
- 2026-12-11T09:34:00Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:34:06Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T09:34:09Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:34:29Z youthful-russet-wren: cold read
- 2026-12-11T09:34:31Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:34:36Z youthful-russet-wren planning → todo
- 2026-12-11T09:34:39Z youthful-russet-wren: renumbered from TASK-MY2BFD
- 2026-12-11T09:37:50Z zesty-russet-adder todo → doing
- 2026-12-11T09:40:01Z zesty-russet-adder: ran work with agent_command
- 2026-12-11T09:40:20Z zesty-russet-adder: wrote the plan
- 2026-12-11T09:40:54Z zesty-russet-adder: changed notes
- 2026-12-11T09:43:15Z zesty-russet-adder: changed summary; ticked acceptance criteria
- 2026-12-11T09:45:26Z zesty-russet-adder: changed owner
- 2026-12-11T09:45:26Z zesty-russet-adder doing → review
- 2026-12-11T09:48:33Z lively-umber-quail: ran review with agent_command
- 2026-12-11T09:51:31Z lively-umber-quail: changed notes
- 2026-12-11T09:51:31Z lively-umber-quail review → done
