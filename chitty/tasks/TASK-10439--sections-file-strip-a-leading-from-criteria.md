---
title: 'Sections file: strip a leading `[ ]` from criteria'
status: todo
created: 2026-12-07
moved_from: TASK-MBH3VW
---

## Description

In a `--sections-file` `## Acceptance Criteria` section, people write criteria as `- [ ] text` or `1. [ ] text`, the way Chitty itself stores them. `parse_sections_file` in `src/chitty/model.py` keeps `[ ] ` as part of the text, so the ticket gets `- [ ] [ ] text` with only the warning `checkbox is kept as text`. Seen on `chitty add` and `chitty edit` on 2026-12-06 and 2026-12-07.

Change `parse_sections_file`, for `## Acceptance Criteria` items only (not `## Questions`):

- Remove a leading `[ ] ` (brackets, space, space). Check for an empty item after removing it, so `- [ ]` is refused with the existing `may only contain one-line list items` error.
- An item starting `[x] ` or `[X] ` raises `TaskError("a sections file cannot tick criteria; tick them with --check")`. Refusing, not ticking, keeps `--check` the only way to tick.
- `[ ]text` with no space is left as text, so `criterion_checkbox_warnings` still warns about it.

Out of scope: `--ac` and `--ac-file`, which keep their warning; replacing versus appending criteria (`TASK-10429`).

## Acceptance Criteria

- [ ] Hypothesis property test `tests/test_sections_file.py::test_criteria_checkbox_prefix` (new): for generated criterion texts and list markers (`- `, `* `, `<n>. `), an `## Acceptance Criteria` section with each item written `[ ] <text>` parses to the same criteria as the plain section, and `chitty add T --sections-file -` with it prints no `checkbox is kept as text` warning; an item written `[x] <text>` or `[X] <text>` raises `TaskError` matching `tick them with --check`; `- [ ]` alone raises the empty-item error. Fails today because `[ ] ` is kept.
- [ ] Regression tests (existing; they must keep passing): `tests/test_sections_file.py::test_sections_round_trip` and `tests/test_sections_file.py::test_list_markers_and_notes`.

## History

- 2026-12-07T22:23:35Z kind-ochre-toad → todo
- 2026-12-07T22:23:50Z kind-ochre-toad todo → planning
- 2026-12-07T22:24:05Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:24:57Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:25:00Z kind-ochre-toad: changed description
- 2026-12-07T22:25:04Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:25:07Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:26:38Z kind-ochre-toad planning → todo
- 2026-12-07T22:30:53Z kind-ochre-toad: renumbered from TASK-MBH3VW
