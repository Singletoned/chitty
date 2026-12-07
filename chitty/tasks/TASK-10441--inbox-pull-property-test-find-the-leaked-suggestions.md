---
title: 'Inbox pull property test: find the leaked suggestions'
status: todo
created: 2026-12-07
moved_from: TASK-TJ97XH
---

## Description

`tests/test_property_inbox.py::test_pull_selected_ids_imports_only_those` fails under `make thorough` because `inbox.list_waiting(store)` returns suggestion IDs the current example did not create (the assertion before the second pull). It reproduces every time with `TEST_TIER=thorough .venv/bin/pytest -p no:cacheprovider --hypothesis-seed=1 tests/test_property_inbox.py::test_pull_selected_ids_imports_only_those` (checked 2026-12-07). A cold reader also saw `test_accepted_suggestion_pulls_with_the_same_title_and_description` in the same file fail once.

The cause is not known. The inbox lives under the session-wide `XDG_DATA_HOME` (`isolated_data_home` in `tests/conftest.py`) and is shared by every Hypothesis example and every test that uses project `target`, but the test's `finally` unlinks its own suggestion files, so where the extra files come from still needs finding. Find it and fix it in the test fixtures or the tests, unless it is a bug in `src/chitty/inbox.py` (then say so in a note and fix that instead). Giving each example its own `XDG_DATA_HOME`, as `test_create_with_path_registers_init_name` does, may be enough, but check that the `store` fixture's `target` registration still works.

## Acceptance Criteria

- [ ] `TEST_TIER=thorough .venv/bin/pytest tests/test_property_inbox.py::test_pull_selected_ids_imports_only_those` passes three runs in a row; before the change it fails within three runs (record the failing run in a note). No new property: the existing one is right once its examples are independent.
- [ ] The seed-1 command in the Description fails before the change and passes after it, and `TEST_TIER=thorough .venv/bin/pytest -p no:cacheprovider tests/test_property_inbox.py` passes with `--hypothesis-seed` 1, 2 and 3 (ignoring `test_create_with_path_registers_init_name`, which `TASK-10440` fixes). A note names the cause.

## History

- 2026-12-07T22:37:23Z kind-ochre-toad → todo
- 2026-12-07T22:37:55Z kind-ochre-toad todo → planning
- 2026-12-07T22:37:58Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:42:14Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:42:19Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T22:42:23Z kind-ochre-toad planning → todo
- 2026-12-07T22:43:46Z kind-ochre-toad: renumbered from TASK-TJ97XH
