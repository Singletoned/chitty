---
title: '`display_path`: show paths with `..` in full'
status: todo
created: 2026-12-07
moved_from: TASK-TQW36F
---

## Description

`display_path` in `src/chitty/run.py` uses `Path.is_relative_to`, which compares path text, so `/z/../z/seg` counts as inside `/z` and is shown as `../z/seg`. Its property test, `tests/test_property_display_path.py::test_paths`, expects such a path to be shown in full, and `make thorough` found it on 2026-12-06 and 2026-12-07 (`root_parts=['z'], parts=[]`).

Change `display_path` so a path with a `..` part is returned unchanged as `str(path)`. Do not resolve symlinks or touch the filesystem.

## Acceptance Criteria

- [ ] Add `@example(root_parts=['z'], parts=[])` to `tests/test_property_display_path.py::test_paths`; `.venv/bin/pytest tests/test_property_display_path.py` fails today with `'../z/seg' == '/z/../z/seg'` and passes after the change in the Description, with the rest of the test unchanged.

## History

- 2026-12-07T22:37:19Z kind-ochre-toad → todo
- 2026-12-07T22:37:46Z kind-ochre-toad todo → planning
- 2026-12-07T22:37:48Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:39:37Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:39:41Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:39:48Z kind-ochre-toad planning → todo
- 2026-12-07T22:43:46Z kind-ochre-toad: renumbered from TASK-TQW36F
