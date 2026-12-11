---
title: Legacy owner key plus owner label crashes fix
status: done
priority: next
difficulty: low
depends_on:
  - TASK-10455
created: 2026-12-11
moved_from: TASK-P83KS3
---

## Description

Chitty 0.12.0 let `chitty add --owner human -l owner:human` write both a legacy `owner: human` key and an `owner:human` label. Reading such a file raises `LegacyOwnerError`, and `owner_to_label` in `src/chitty/store.py` then appends a second `owner:human` label. `Frontmatter.model_validate` raises an uncaught pydantic `ValidationError` (`multiple owner labels`), so `chitty fix` and `chitty run` crash with a traceback. In plinth this stopped the runner.

A valid file has at most one `owner:` label. Fix, in `owner_to_label`, comparing the owner after TASK-10455 strips any leading `@`:
- labels already hold `owner:<same owner>`: remove the `owner` key and add no label;
- labels hold a different `owner:` label: raise `TaskError` naming both owners. The branch read in `store.py` already adds the file path to a `TaskError`.

`chitty add` already refuses `--owner` with a different `owner:` label and stores a matching pair once, so it needs no change.

Out of scope: making `chitty fix` report files it skips because of an error.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_owner_label.py::test_owner_to_label_drops_key_with_matching_label`: for generated owners, other labels and block or flow label layouts (as in `test_owner_to_label_adds_no_blank_lines`), with the legacy key written as `<owner>` or `"@<owner>"` and an `owner:<owner>` label among the labels, `owner_to_label` leaves no `owner:` key, keeps the other labels in order, and leaves exactly one `owner:<owner>` label.
- [x] New test `tests/test_owner_label.py::test_owner_to_label_refuses_conflicting_label`: `owner_to_label` on a file with legacy owner `alice` (and again with `"@alice"`) and label `owner:bob` raises `TaskError` whose message contains `alice` and `bob`.
- [x] New test `tests/test_owner_label.py::test_legacy_owner_with_matching_label_fix`: with a working-tree ticket holding `owner: human` and label `owner:human`, `chitty fix` exits 0 and `chitty check` then reports no problem for that ticket.

## Plan

Add property, conflict and CLI regression tests; verify they fail before fixing migration. Compare the normalized legacy owner with existing owner labels, preserve matching labels and reject conflicts, then run formatting and checks.

## Notes

### 2026-12-11T09:58:52Z tidy-ebony-puffin

Before the fix, all four new test cases failed with multiple owner labels validation errors. After the fix, the focused tests, make check and make test pass.

### 2026-12-11T10:06:50Z friendly-quartz-toad

Reviewed: complete diff inspected; make check and make test pass (1888 tests).
1: pass - property test passes on branch; on merge base with branch tests and PYTHONPATH=src it fails with multiple owner labels.
2: pass - both conflict cases pass on branch; on merge base they fail with multiple owner labels ValidationError.
3: pass - CLI fix and check test passes on branch; on merge base fix fails with multiple owner labels ValidationError.

## Summary

Legacy owner migration preserves a matching owner label and rejects conflicting owners with a TaskError. Added property, conflict and CLI regression coverage; make check and make test pass.

## History

- 2026-12-11T09:36:07Z youthful-russet-wren → backlog
- 2026-12-11T09:36:07Z youthful-russet-wren: changed notes
- 2026-12-11T09:36:36Z youthful-russet-wren backlog → planning
- 2026-12-11T09:36:39Z youthful-russet-wren: replaced notes; changed title, priority, difficulty, dependencies, description, acceptance criteria
- 2026-12-11T09:36:41Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:37:06Z youthful-russet-wren: cold read
- 2026-12-11T09:37:08Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:37:17Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T09:37:20Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:37:45Z youthful-russet-wren: cold read
- 2026-12-11T09:37:47Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:37:54Z youthful-russet-wren: changed description
- 2026-12-11T09:37:54Z youthful-russet-wren planning → todo
- 2026-12-11T09:37:58Z youthful-russet-wren: renumbered from TASK-P83KS3
- 2026-12-11T09:53:23Z tidy-ebony-puffin todo → doing
- 2026-12-11T09:55:30Z tidy-ebony-puffin: ran work with agent_command
- 2026-12-11T09:55:48Z tidy-ebony-puffin: wrote the plan
- 2026-12-11T09:58:52Z tidy-ebony-puffin: changed notes, summary
- 2026-12-11T10:00:51Z tidy-ebony-puffin: changed owner
- 2026-12-11T10:00:51Z tidy-ebony-puffin doing → review
- 2026-12-11T10:03:54Z friendly-quartz-toad: ran review with agent_command
- 2026-12-11T10:06:50Z friendly-quartz-toad: changed notes; ticked acceptance criteria
- 2026-12-11T10:06:50Z friendly-quartz-toad review → done
