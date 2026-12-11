---
title: Legacy `@` owners crash 0.13.0 reads
status: todo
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

- [ ] Extend the Hypothesis property test `tests/test_owner_label.py::test_owner_to_label_adds_no_blank_lines` with a generated flag that writes the legacy owner as `"@<owner>"`; the migrated labels must still equal `[*labels, f"owner:{owner}"]`.
- [ ] New test `tests/test_owner_label.py::test_legacy_at_owner_on_another_branch`, built like `test_legacy_owner_on_another_branch` with `owner: "@agent"`: `chitty list --all` exits 0 and `chitty show TASK-1 --json` gives owner `agent`.
- [ ] New test `tests/test_owner_label.py::test_legacy_at_owner_fix`: with a working-tree ticket holding `owner: "@agent"`, `chitty fix` leaves no `owner:` key and label `owner:agent`.
- [ ] New test `tests/test_owner_label.py::test_owner_to_label_refuses_bare_at`: `owner_to_label` on a file with `owner: "@"` raises `ChittyError`.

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
