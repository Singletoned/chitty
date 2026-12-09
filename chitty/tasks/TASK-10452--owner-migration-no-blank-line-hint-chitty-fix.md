---
title: 'Owner migration: no blank line, hint `chitty fix`'
status: todo
created: 2026-12-09
moved_from: TASK-PWCBJB
---

## Description

`chitty fix` moves a legacy `owner: <name>` frontmatter key into an `owner:<name>` label with `owner_to_label` in `src/chitty/store.py`. It deletes the key and its value but leaves the line's newline, so the migrated frontmatter has a blank line where `owner:` was. echonomicon hit this on 18 files on 2026-12-09 and stripped the lines with a script. Also, `chitty check` and `chitty list` report only `unknown frontmatter key 'owner'`, with no hint that `chitty fix` repairs it.

Change:

- In `owner_to_label`, remove the owner line if nothing but whitespace remains after removing the key; otherwise keep the remaining text, including an inline comment (`test_legacy_owner_migration_preserves_frontmatter_comments` keeps `# inline owner`).
- Make the `LegacyOwnerError` message raised in `src/chitty/model.py` say `legacy owner key: run chitty fix` (with `chitty fix` in backticks).

Out of scope: `parent_to_label` and other migrations.

Regression tests: `tests/test_owner_label.py`.

## Acceptance Criteria

- [ ] Property test `tests/test_owner_label.py::test_owner_to_label_adds_no_blank_lines` (Hypothesis): for valid frontmatter with no blank lines, varying where the `owner:` line sits among the other keys, a valid non-empty owner name (written as safe YAML), and whether `labels` is absent, a block list or a flow list of valid labels with no owner label, `owner_to_label` returns frontmatter with no blank lines and no `owner:` key, and `parse` reads the existing labels in order followed by `owner:<name>`.
- [ ] `tests/test_owner_label.py::test_legacy_owner_check_names_fix`: in an otherwise clean repository, `chitty check` on `TASK-1` with a legacy `owner: human` key prints a problem line for `TASK-1` that contains `chitty fix`.

## History

- 2026-12-09T21:08:22Z quick-white-gannet → backlog
- 2026-12-09T21:08:22Z quick-white-gannet: changed notes
- 2026-12-09T21:18:35Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-PWCBJB
- 2026-12-09T21:23:06Z quick-white-gannet to-plan → planning
- 2026-12-09T21:23:30Z quick-white-gannet: changed title, description, acceptance criteria
- 2026-12-09T21:23:32Z quick-white-gannet planning → cold-read
- 2026-12-09T21:23:57Z quick-white-gannet: cold read
- 2026-12-09T21:24:00Z quick-white-gannet cold-read → planning
- 2026-12-09T21:24:11Z quick-white-gannet: changed description, acceptance criteria
- 2026-12-09T21:24:14Z quick-white-gannet planning → cold-read
- 2026-12-09T21:24:40Z quick-white-gannet: cold read
- 2026-12-09T21:24:43Z quick-white-gannet cold-read → planning
- 2026-12-09T21:24:49Z quick-white-gannet: replaced notes
- 2026-12-09T21:24:49Z quick-white-gannet planning → todo
