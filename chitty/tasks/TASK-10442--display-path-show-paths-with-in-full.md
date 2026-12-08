---
title: '`display_path`: show paths with `..` in full'
status: done
created: 2026-12-07
moved_from: TASK-TQW36F
---

## Description

`display_path` in `src/chitty/run.py` uses `Path.is_relative_to`, which compares path text, so `/z/../z/seg` counts as inside `/z` and is shown as `../z/seg`. Its property test, `tests/test_property_display_path.py::test_paths`, expects such a path to be shown in full, and `make thorough` found it on 2026-12-06 and 2026-12-07 (`root_parts=['z'], parts=[]`).

Change `display_path` so a path with a `..` part is returned unchanged as `str(path)`. Do not resolve symlinks or touch the filesystem.

## Acceptance Criteria

- [x] Add `@example(root_parts=['z'], parts=[])` to `tests/test_property_display_path.py::test_paths`; `.venv/bin/pytest tests/test_property_display_path.py` fails today with `'../z/seg' == '/z/../z/seg'` and passes after the change in the Description, with the rest of the test unchanged.

## Plan

Add the explicit failing property-test example, verify the failure, then preserve paths containing parent components and run checks and tests.

## Notes

### 2026-12-08T05:30:18Z open-navy-dormouse

Reviewed: implementation preserves parent-containing paths without filesystem access; make check and make test pass (1813 tests).
1: pass - .venv/bin/pytest -q tests/test_property_display_path.py passes; in a detached merge-base worktree with the test diff applied and PYTHONPATH set to its src, the same pytest command fails with '../z/seg' == '/z/../z/seg' for the explicit example. The rest of the test is unchanged.

## Summary

Preserved paths containing parent components without filesystem access. The explicit property-test example failed before the fix with the expected mismatch and passes afterward; make check and make test pass.

## History

- 2026-12-07T22:37:19Z kind-ochre-toad → todo
- 2026-12-07T22:37:46Z kind-ochre-toad todo → planning
- 2026-12-07T22:37:48Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:39:37Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:39:41Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:39:48Z kind-ochre-toad planning → todo
- 2026-12-07T22:43:46Z kind-ochre-toad: renumbered from TASK-TQW36F
- 2026-12-08T05:00:32Z daring-dusky-urchin todo → doing
- 2026-12-08T05:05:06Z daring-dusky-urchin: wrote the plan
- 2026-12-08T05:11:03Z daring-dusky-urchin: changed summary; ticked acceptance criteria
- 2026-12-08T05:17:29Z daring-dusky-urchin: changed owner
- 2026-12-08T05:17:29Z daring-dusky-urchin doing → review
- 2026-12-08T05:30:18Z open-navy-dormouse: changed notes
- 2026-12-08T05:30:18Z open-navy-dormouse review → done
