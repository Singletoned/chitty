---
title: Warn about ignored `[contexts.*]` keys in check
status: done
labels:
  - needs-minor
priority: medium
difficulty: low
created: 2026-12-11
moved_from: TASK-JX6NXE
---

## Description

Since contexts were removed ("One `tasks` context: ignore `[contexts]`", `TASK-10185`), `RepoConfig._resolve_prefixes` in `src/chitty/config.py` ignores keys in `[contexts.*]` tables, silently (`tests/test_config.py::test_context_tables_are_ignored_silently`). Repositories set up earlier still have keys there that do nothing. Echonomicon's `chitty.toml` has `review = false` under `[contexts.human]` and `random_ids = true` under `[contexts.backlog]`. On 2026-12-09 its owner expected `review = false` to let them close `HUMAN-` tickets without review, and lost time when it did not.

Effective keys: with a top-level `prefix`, none; without one, only `prefix` and `old_prefixes` in the `default_context` table. Every other key in a `[contexts.*]` table is ignored.

Change: a whole-repository `chitty check` (no paths given, like `_guide_warnings` in `src/chitty/check.py`) reports one `warning` per `[contexts.*]` table holding ignored keys, naming the table and each ignored key and saying to delete them because contexts were removed. Read the raw config: `chitty.toml`, or `[tool.chitty]` in `pyproject.toml`. Loading the config stays silent, so other commands print nothing new. Put the rule in a pure function, `ignored_context_keys(settings) -> dict[str, list[str]]` in `src/chitty/config.py`, that takes the raw settings mapping.

Out of scope: removing the keys automatically; per-context review settings (person-owned tickets need review like any other, decided in `TASK-262`).

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_config.py::test_ignored_context_keys_partition`: for generated settings (with or without top-level `prefix`; generated context tables and keys, including `prefix` and `old_prefixes`; and `contexts` values that are not tables), `ignored_context_keys` lists every ignored key exactly once under its table, never an effective key, and nothing when `contexts` is not a table.
- [x] New test `tests/test_check.py::test_warns_about_ignored_context_keys`: for both `chitty.toml` and `pyproject.toml`, with top-level `prefix = "TASK"`, `[contexts.human]` holding `prefix = "HUMAN"` and `review = false`, and `[contexts.backlog]` holding `random_ids = true`: a whole-repository `chitty check` exits 0 and prints two warnings, one naming `contexts.human` with `prefix` and `review`, one naming `contexts.backlog` with `random_ids`. `chitty check` given a ticket ID prints neither.
- [x] Regression tests: `tests/test_config.py::test_context_tables_are_ignored_silently` passes.

## Plan

Reuse the existing config source selection and raw TOML parsing for whole-repository check warnings; implement the ignored-key partition as a pure function and cover it with generated settings and CLI tests for both config formats.

## Notes

### 2026-12-11T12:07:26Z intrepid-zinc-raven

Before the implementation, the new property test failed because the function was absent and both CLI cases failed because no context warnings were emitted. The shared legacy test fixture also produced warnings; check-focused tests now remove its ignored human table when testing unrelated diagnostics.

### 2026-12-11T12:13:54Z golden-khaki-yellowhammer

Reviewed: implementation and complete diff checked; make check passed.
1: pass - test_ignored_context_keys_partition passes; on merge base with branch tests and PYTHONPATH=src it fails with AttributeError for missing ignored_context_keys.
2: pass - test_warns_about_ignored_context_keys passes for both config formats; on merge base with branch tests and PYTHONPATH=src both cases fail with zero warnings instead of two.
3: pass - test_context_tables_are_ignored_silently passes.

## Summary

Whole-repository checks warn once per context table about ignored keys from either config format; loading and ticket-scoped checks remain silent. Added partition property and CLI coverage, updated config design notes. Verified make check and make test (1929 passed), plus focused tests after the final warning wording change.

## History

- 2026-12-11T09:39:32Z youthful-russet-wren → backlog
- 2026-12-11T09:39:33Z youthful-russet-wren: changed notes
- 2026-12-11T09:42:34Z youthful-russet-wren backlog → planning
- 2026-12-11T09:42:48Z youthful-russet-wren: replaced notes; changed title, labels, priority, difficulty, description, acceptance criteria
- 2026-12-11T09:43:33Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:43:55Z youthful-russet-wren: cold read
- 2026-12-11T09:43:58Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:45:22Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T09:46:01Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:46:28Z youthful-russet-wren: cold read
- 2026-12-11T09:46:30Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:47:36Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T09:47:39Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:48:07Z youthful-russet-wren: cold read
- 2026-12-11T09:48:10Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:49:25Z youthful-russet-wren planning → todo
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-JX6NXE
- 2026-12-11T11:54:43Z intrepid-zinc-raven todo → doing
- 2026-12-11T11:57:01Z intrepid-zinc-raven: ran work with agent_command
- 2026-12-11T11:57:14Z intrepid-zinc-raven: wrote the plan
- 2026-12-11T12:07:26Z intrepid-zinc-raven: changed notes, summary
- 2026-12-11T12:09:36Z intrepid-zinc-raven: changed owner
- 2026-12-11T12:09:36Z intrepid-zinc-raven doing → review
- 2026-12-11T12:12:54Z golden-khaki-yellowhammer: ran review with agent_command
- 2026-12-11T12:13:54Z golden-khaki-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-11T12:13:54Z golden-khaki-yellowhammer review → done
