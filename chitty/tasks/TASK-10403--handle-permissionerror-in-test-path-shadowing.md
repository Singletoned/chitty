---
title: Handle PermissionError in test PATH shadowing
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-HXSYYD
---

## Description

In `tests/support.py`, `path_without_executables` checks `(source / name).exists()` and `(source / name).is_symlink()` for each directory in `PATH`.

When tests run inside a restricted sandbox where a `PATH` entry (for example `~/.local/bin/claude`) cannot be `stat()`ed, `Path.exists()` raises `PermissionError` and fails setup for every test using the `repo` or `cli` fixture.

Handling `PermissionError` (e.g. treating an unreadable `PATH` entry as skipped or unshadowable) would let the test suite run cleanly inside sandboxes without needing elevated permissions.

## Notes

### 2026-12-07T21:40:14Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:14Z kind-ochre-toad → backlog
- 2026-12-07T21:40:14Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-HXSYYD
- 2026-12-07T22:21:12Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:06:24Z plan-loop: changed owner
- 2026-12-07T23:06:24Z plan-loop to-plan → planning
