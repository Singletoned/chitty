---
title: Legacy `owner` plus `parent` keys break every read
status: done
labels:
  - bug
priority: medium
created: 2026-12-16
moved_from: TASK-QQDN9X
---

## Description

Chitty 0.12.0 and older could write a ticket with both a legacy `owner:` key and a legacy `parent:` key. Reading such a file raises a plain `TaskError` (`unknown frontmatter key 'owner'; parent was replaced by epic:<ID> labels; ...`), because `_load_frontmatter` in `src/chitty/model.py` only raises `LegacyOwnerError` or `LegacyParentError` when that key is the only error. So `chitty list` fails on every branch while the file is on `main` (spend-model hit this, 2026-12-15). The way out does not work either: on `main`, `chitty init` crashes with a pydantic traceback in `parent_to_label` (`src/chitty/store.py`), and `chitty fix` reports the file as unresolved.

Fix: treat a file whose only frontmatter errors are a valid legacy `owner` and a valid legacy `parent` like a file with one of them. Reads migrate both in memory, on any ref and in the working tree. On `main`, `chitty init` rewrites such a file with both keys moved to labels, so the error message's advice works. In both cases the result is an `owner:<owner>` label (one leading `@` stripped, as today) and an `epic:<parent>` label, without duplicating a label already present.

Mark the legacy handling with a code comment: on the definitions and migration branches for legacy `owner` and `parent` keys, new and existing (such as `LegacyOwnerError`, `LegacyParentError`, `owner_to_label`, `parent_to_label`, and the branches that call them in `model.py`, `store.py` and `check.py`), not on imports. The comment says it is legacy migration code, to be removed once all repositories have been converted.

Out of scope: letting commands go on past an unrelated ticket that is malformed in some other way (suggestion 1 of the report); changing the error's wording; `chitty init` migrating a legacy `owner` key on its own (`chitty fix` does that).

Regression tests: `tests/test_owner_label.py`.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_owner_label.py::test_legacy_owner_and_parent_read_together`: for generated owners (`<owner>` or `"@<owner>"`), a ticket ID as `parent`, other labels (sometimes already holding the matching `owner:` or `epic:` label) and block or flow label layouts, reading a working-tree file with both keys keeps the existing labels in place and ends with exactly one `owner:<owner>` and one `epic:<parent>` label; the same file with an extra unknown key still fails to read.
- [x] New test `tests/test_owner_label.py::test_legacy_owner_and_parent_on_another_branch`, built like `test_legacy_owner_on_another_branch` with both `owner: human` and `parent: TASK-2`: `chitty list --all` exits 0, and `chitty show TASK-1 --json` gives owner `human` and an `epic:TASK-2` label.
- [x] New test `tests/test_owner_label.py::test_legacy_owner_and_parent_init`, run both with the current `chitty_version` in `chitty.toml` and with one at or below `LAST_SHARED_PLANNING_VERSION`: on `main` with a committed `todo` ticket holding `owner: human` and `parent: TASK-2`, `chitty init` exits 0, and the file then has neither key, has labels `owner:human` and `epic:TASK-2`, and `chitty check` reports no problem for it.

## Plan

Add regression coverage for combined legacy fields, then classify the combined validation error and migrate both fields in order for reads and init while retaining existing single-field behavior. Mark migration code for eventual removal and run checks.

## Notes

### 2026-12-17T23:24:07Z honest-silver-eel

Before the fix, the new working-tree and branch tests failed on the combined unknown-key error; both init version cases failed with the parent migration validation traceback. The initial init fixture lacked Git initialization; corrected it before confirming those failures.

### 2026-12-17T23:42:31Z zesty-hazel-stoat

Reviewed: Combined migration and regression coverage verified; make check and make test passed (2095 tests).
1: pass - test_legacy_owner_and_parent_read_together passed in make test, covering generated labels, layouts, prefixes and unknown keys.
2: pass - test_legacy_owner_and_parent_on_another_branch passed in make test.
3: pass - both versions of test_legacy_owner_and_parent_init passed in make test, including chitty check.

## Summary

Combined legacy owner and parent keys now migrate on reads and init, preserving existing labels. Added generated working-tree coverage and branch and init regressions. make check and make test pass; the new tests were confirmed failing before the fix.

## History

- 2026-12-16T20:55:22Z golden-white-urchin → backlog
- 2026-12-16T20:58:54Z golden-white-urchin: changed labels, priority, notes
- 2026-12-16T20:58:54Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QQDN9X
- 2026-12-17T11:12:23Z plan-loop: changed owner
- 2026-12-17T11:12:23Z plan-loop to-plan → planning
- 2026-12-17T11:15:39Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T11:15:40Z plan-loop planning → cold-read
- 2026-12-17T11:16:09Z plan-loop: cold read
- 2026-12-17T11:16:09Z plan-loop cold-read → planning
- 2026-12-17T11:16:24Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:16:25Z plan-loop planning → cold-read
- 2026-12-17T11:16:48Z plan-loop: cold read
- 2026-12-17T11:16:49Z plan-loop cold-read → planning
- 2026-12-17T11:16:58Z plan-loop: changed acceptance criteria
- 2026-12-17T11:16:59Z plan-loop planning → cold-read
- 2026-12-17T11:17:21Z plan-loop: cold read
- 2026-12-17T11:17:22Z plan-loop cold-read → planning
- 2026-12-17T11:17:26Z plan-loop planning → to-approve
- 2026-12-17T11:17:51Z plan-loop: changed owner
- 2026-12-17T17:34:44Z plan-loop: changed description
- 2026-12-17T17:34:48Z plan-loop to-approve → planning
- 2026-12-17T17:34:49Z plan-loop planning → cold-read
- 2026-12-17T17:35:16Z plan-loop: cold read
- 2026-12-17T17:35:17Z plan-loop cold-read → planning
- 2026-12-17T17:35:22Z plan-loop: changed description
- 2026-12-17T17:35:23Z plan-loop planning → to-approve
- 2026-12-17T23:09:12Z human to-approve → todo
- 2026-12-17T23:20:06Z honest-silver-eel todo → doing
- 2026-12-17T23:23:02Z honest-silver-eel: ran work with agent_command
- 2026-12-17T23:23:20Z honest-silver-eel: wrote the plan
- 2026-12-17T23:24:07Z honest-silver-eel: changed notes
- 2026-12-17T23:33:20Z honest-silver-eel: changed owner, summary
- 2026-12-17T23:33:20Z honest-silver-eel doing → review
- 2026-12-17T23:39:09Z zesty-hazel-stoat: ran review with agent_command
- 2026-12-17T23:42:31Z zesty-hazel-stoat: changed notes; ticked acceptance criteria
- 2026-12-17T23:42:31Z zesty-hazel-stoat review → done
