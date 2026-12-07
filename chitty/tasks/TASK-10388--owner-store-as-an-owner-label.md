---
title: 'Owner: store as an `owner:` label'
status: done
labels:
  - epic:owner-labels
  - needs-minor
created: 2026-12-07
moved_from: TASK-CVQV5V
---

## Description

Store a ticket's owner as a label `owner:<name>` instead of the `owner` frontmatter field. This removes one field and makes owner work like `epic:` labels (`model.py:88-91`).

- `Frontmatter` in `src/chitty/model.py`: remove the `owner` field (from the class, `FIELD_ORDER` and the `@field_validator("title", "owner")` at line 275). Add a read-only `owner` property that returns the value of the one `owner:` label, or `None`. Code that reads `.owner` keeps working.
- Validate at the boundary: a ticket with two `owner:` labels, an empty `owner:` label, or an owner containing CR, LF or NUL is refused when parsed and when edited. The error names the ticket.
- Writing: replace the `with_field("owner", ...)` calls at `store.py:386` (`Edit.apply`) and `store.py:3068` with a helper that replaces any `owner:` label (`''` or `None` removes it). In `Edit.apply`, it must work on the labels as changed earlier in the same edit, so `--add-label x --owner y` keeps both. `new_task` and `import_backlog.py:115` (`assignee`) go through the same helper. `chitty add --owner`, `chitty edit --owner` and the MCP `owner` arguments keep working.
- `--json` output keeps an `owner` key: `as_dict()` (`model.py` near line 362) adds it from the property, because `model_dump` leaves properties out.
- Old files: copy the legacy `parent` pattern. `parse` raises a new `LegacyOwnerError` (like `LegacyParentError`, `model.py:189`) for a file whose only problem is an `owner:` frontmatter key, and a text function `owner_to_label` (like `parent_to_label`, `store.py:2920`) rewrites it. Reading copies from other branches (`store.py:842`) falls back to `owner_to_label` as it does for parent, so unrebased branches still load. `chitty fix` (`check.py:184`) catches `LegacyOwnerError` before its `except ChittyError: continue`, rewrites the file with `owner_to_label`, and writes it even when `depends_on` is unchanged. In the same commit, run `chitty fix` on this repository.
- Update `docs/plan/task-file.md` (lines 11 and 54) and test fixtures that write an `owner:` key (for example `tests/support.py:173`, `tests/ticket_strategies.py:54`, `tests/test_model.py`).

Out of scope: what the owner means for selection, `untestable`, the `human` context.

## Acceptance Criteria

- [x] A Hypothesis property test in `tests/test_owner_label.py`: for any non-empty owner without CR, LF or NUL set with `chitty edit --owner`, the saved file has exactly one `owner:<value>` label and no `owner` key, and `chitty show --json` reports that owner; `--owner ''` then leaves no `owner:` label.
- [x] `tests/test_owner_label.py::test_owner_label_refusals`: `chitty edit --add-label owner:b` on a ticket labelled `owner:a` fails naming the ticket; `chitty edit --owner` with a CR in the value fails; a file written by hand with two `owner:` labels makes `chitty check` fail naming it.
- [x] `tests/test_owner_label.py::test_legacy_owner_key_migrated`: a file with `owner: human` in its frontmatter is reported by `chitty check`; after `chitty fix` it has the label `owner:human`, no `owner` key, and `chitty show` reports owner `human`. A copy with `owner: human` on another branch still loads.

## Plan

Preserve unrelated frontmatter text during legacy owner migration using targeted YAML edits; add regression tests proving comments survive fix, then run checks and tests.

## Notes

### 2026-12-07T21:40:16Z vivid-violet-raven

Decided: migrate an unchanged source copy in a ticket worktree -> allow owner-only repair, because its bytes match the selected source; retain the existing skip for divergent copies. Baseline property test failed against HEAD: the saved labels lacked owner:0. Repository fix migrated 86 files; it skipped TASK-10386 because its selected branch differs from this worktree, leaving one reported legacy owner until that branch lands or is migrated.

### 2026-12-07T21:55:37Z calm-ginger-toad

Review failed (work): Legacy owner migration silently deletes frontmatter comments; preserve them when moving the owner into labels.
1: pass - tests/test_owner_label.py::test_owner_round_trip passes; on the merge base with PYTHONPATH=src it fails because labels are ['x'] instead of ['x', 'owner:0'].
2: pass - test_owner_label_refusals passes; on the merge base it fails because adding a second owner label exits 0.
3: pass - test_legacy_owner_key_migrated and test_legacy_owner_on_another_branch pass; on the merge base the migration test fails because check exits 0 for the legacy key. The branch-read test also passes on the base because that version natively reads legacy owners.
defect: fail - Running owner_to_label on a valid legacy ticket with a '# important' frontmatter comment produces migrated frontmatter without that comment. chitty fix uses this function, so upgrading loses user data; preserve existing comments and other unrelated frontmatter text. Reproduced with .venv/bin/python importing chitty.store.owner_to_label and passing frontmatter containing title, '# important', status, owner and created.

### 2026-12-07T22:02:39Z golden-indigo-toad

Regression test failed before the fix: legacy owner migration discarded frontmatter comments. Added coverage for block and flow label layouts; make check and make test pass.

### 2026-12-07T22:10:58Z quick-maroon-crane

Reviewed: make check and make test passed (1791 tests); the earlier comment-loss finding is resolved by the migration comment tests. The repository's chitty check currently reports legacy owners in TASK-10386 and TASK-10435 from divergent sources.
1: pass - test_owner_round_trip passes; on the merge base with PYTHONPATH=src it fails with labels ['x'] instead of ['x', 'owner:0'].
2: pass - test_owner_label_refusals passes; on the merge base the edit adding a second owner label exits 0 instead of 1.
3: pass - test_legacy_owner_key_migrated and test_legacy_owner_on_another_branch pass; on the merge base the migration test fails because check exits 0. The branch test passes on the base because it already supports legacy owner keys.

## Summary

Owner labels and legacy migration implemented; migration now preserves unrelated frontmatter comments and label formatting. make check and make test pass (1791 tests). Original owner property and comment regression tests failed before their fixes. One divergent legacy ticket source was safely skipped during repository migration, as noted.

## History

- 2026-12-07T17:32:11Z plucky-ebony-falcon → planning
- 2026-12-07T17:32:23Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T17:32:28Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T17:33:54Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T17:35:38Z plucky-ebony-falcon: changed description, acceptance criteria
- 2026-12-07T17:35:38Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T17:35:47Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:11:41Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:13:36Z plucky-ebony-falcon: changed description
- 2026-12-07T21:13:36Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:13:38Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:14:26Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:14:53Z plucky-ebony-falcon: renumbered from TASK-CVQV5V
- 2026-12-07T21:27:45Z vivid-violet-raven todo → doing
- 2026-12-07T21:29:59Z vivid-violet-raven: wrote the plan
- 2026-12-07T21:40:16Z vivid-violet-raven: changed notes
- 2026-12-07T21:42:44Z vivid-violet-raven: changed summary; ticked acceptance criteria
- 2026-12-07T21:46:33Z vivid-violet-raven: changed owner
- 2026-12-07T21:46:33Z vivid-violet-raven doing → review
- 2026-12-07T21:55:37Z calm-ginger-toad: changed notes
- 2026-12-07T21:55:37Z calm-ginger-toad review → doing
- 2026-12-07T21:58:51Z golden-indigo-toad: wrote the plan
- 2026-12-07T22:02:39Z golden-indigo-toad: changed notes, summary
- 2026-12-07T22:04:38Z golden-indigo-toad: changed owner
- 2026-12-07T22:04:38Z golden-indigo-toad doing → review
- 2026-12-07T22:10:58Z quick-maroon-crane: changed notes
- 2026-12-07T22:10:58Z quick-maroon-crane review → done
