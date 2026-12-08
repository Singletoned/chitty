---
title: 'Inbox `repo` file: keep trailing spaces'
status: done
created: 2026-12-07
moved_from: TASK-S9YBRY
---

## Description

`register_project` in `src/chitty/config.py` writes a repository path to the inbox `repo` file as `<path>\n` (or an empty string when there is no root), but every reader uses `.read_text().strip()`: three in `src/chitty/config.py` (`_dead_inbox`, the one after it, and `register_project`) and one in `init_repo` in `src/chitty/store.py`. A directory name ending in a space, which is valid, loses it, so the stored and current paths never match. `make thorough` found it on 2026-12-06 (`tests/test_property_inbox.py::test_create_with_path_registers_init_name`, `name='0 '`).

Add one helper in `src/chitty/config.py` that reads the file and returns `""` when its content is only whitespace (so `test_registered_projects_hides_only_dead_inboxes` keeps treating a whitespace-only owner as empty), and otherwise removes only the final `\n`. Use it in all four places.

## Acceptance Criteria

- [x] Add `@example(name='0 ')` to `tests/test_property_inbox.py::test_create_with_path_registers_init_name` and make its comparison remove only the final newline; it fails today and passes after the change.
- [x] In `tests/test_property_inbox.py::test_create_with_path_registers_init_name`, add `@example(name='0 ')`, compare the file with only the final newline removed, and call `suggest` to the same directory a second time, which must succeed (it goes through `register_project`'s reader). Fails today for `name='0 '` and passes after the change.
- [x] Regression tests: `tests/test_property_inbox.py::test_registered_projects_hides_only_dead_inboxes`.

## Plan

Add the explicit trailing-space property example and repeat suggestion, verify it fails before the fix, then centralize inbox owner reading with newline-only removal and run regression checks.

## Notes

### 2026-12-08T04:00:59Z friendly-hazel-ibis

The requested example initially passed on unfixed code: a missing stripped-path sibling makes registration silently rewrite the owner. Added an existing sibling named 0 for the 0-space example; the repeat suggestion then fails before the fix with a false ownership conflict.

### 2026-12-08T04:24:05Z golden-hazel-kestrel

Reviewed:
1: pass - The explicit trailing-space example and newline-only comparison pass on the branch. With the test diff applied to the merge base, `.venv/bin/pytest -q tests/test_property_inbox.py::test_create_with_path_registers_init_name` fails on `name='0 '` with a false ownership conflict.
2: pass - The same test calls suggest twice; the branch passes and the merge-base run fails on the second call as above.
3: pass - `.venv/bin/pytest -q tests/test_property_inbox.py::test_registered_projects_hides_only_dead_inboxes` passes. `make check` passes.

## Summary

Preserved trailing spaces when reading inbox owner paths in registration, listing and init. Added the explicit trailing-space property example and repeat suggestion with a conflicting stripped-path sibling; confirmed it fails before the fix. make check and make test pass.

## History

- 2026-12-07T22:37:21Z kind-ochre-toad → todo
- 2026-12-07T22:37:50Z kind-ochre-toad todo → planning
- 2026-12-07T22:37:53Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:39:58Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:40:02Z kind-ochre-toad: changed description, acceptance criteria
- 2026-12-07T22:40:04Z kind-ochre-toad planning → todo
- 2026-12-07T22:43:46Z kind-ochre-toad: renumbered from TASK-S9YBRY
- 2026-12-08T03:55:27Z friendly-hazel-ibis todo → doing
- 2026-12-08T04:00:16Z friendly-hazel-ibis: wrote the plan
- 2026-12-08T04:00:59Z friendly-hazel-ibis: changed notes
- 2026-12-08T04:07:44Z friendly-hazel-ibis: changed summary
- 2026-12-08T04:17:24Z friendly-hazel-ibis: changed owner
- 2026-12-08T04:17:24Z friendly-hazel-ibis doing → review
- 2026-12-08T04:24:05Z golden-hazel-kestrel: changed notes; ticked acceptance criteria
- 2026-12-08T04:24:05Z golden-hazel-kestrel review → done
