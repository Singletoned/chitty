---
title: 'Dead `random_ids` and context `review` code: remove'
status: done
labels:
  - epic:TASK-262
difficulty: low
depends_on:
  - TASK-10185
  - TASK-10183
created: 2026-12-03
moved_from: TASK-DKJWTQ
---

## Description

- Part of removing contexts (`TASK-262`), after `TASK-10185`, which drops every `[contexts.*]` setting except the selected prefix. `random_ids` and per-context `review` can then never be set, so the code for them is dead.
- Remove `random_ids` and `review` from `ContextConfig` in `src/chitty/config.py`.
- In `src/chitty/store.py` remove `_random_number` and the `random_ids` branches in `add`, `_edit_stored` (the refusal that says `is in a random-ID context`), `new_id`, `next_number`, and `_plan_provisional_renumbering` (the `sequential` mapping, both checks against it and the `in random-ID context` refusal). `TASK-10183` has already removed `move`. `review_required` becomes `self.config.review`; inline it and remove the method. Keep `RANDOM_ID_ATTEMPTS`, which provisional IDs use.
- In `src/chitty/cli.py` remove the `random_ids` check in `add` and the `random_ids` words in the `renumber` help.
- `_remove_unknown_configuration_keys` in `src/chitty/config.py` stops looking inside `[contexts.*]` tables, so a repository that still has `random_ids = true` gets no unknown-key warning. Adjust the existing test in `tests/test_config.py` that expects `contexts.tasks.colour`.
- Delete or adjust tests that call `_random_number` or `review_required`. Remove `random_ids` from `README.md` and `docs/plan/` if any mention is left.
- Out of scope: `Repo.contexts()`, `default_context`, `chitty move`.
- No property test: this removes code; the existing suite covers what is kept.

## Acceptance Criteria

- [x] New test `tests/test_config.py::test_context_tables_are_ignored_silently`: loading a config with `prefix = "WORK"` and `[contexts.backlog]` containing `random_ids = true` and `colour = "red"` prints nothing to stderr. It fails today: stderr names `contexts.backlog.colour`.
- [x] `rg 'random_ids|_random_number|review_required|random-ID' src` prints nothing. It prints matches today.
- [x] Regression tests: `make check` and `make test` pass.

## Plan

Remove obsolete context settings and random-ID paths, retain sequential and provisional allocation, silence legacy context table warnings, and update tests and documentation. Verify the new warning test fails before the fix, then run formatting, checks and tests.

## Notes

### 2026-12-06T15:26:32Z friendly-jade-jay

The new silent-context test fails before the fix: stderr reports contexts.backlog.colour.

### 2026-12-06T15:37:29Z brisk-ebony-urchin

Reviewed:
1: pass - New test passes in make test; with branch test applied at merge base, PYTHONPATH=<baseline>/src python -m pytest tests/test_config.py::test_context_tables_are_ignored_silently -q fails on contexts.backlog.colour warning.
2: pass - rg 'random_ids|_random_number|review_required|random-ID' src returns no matches.
3: pass - make check and make test pass (1765 tests, 747 subtests).

## Summary

Removed obsolete context random-ID and review overrides, silently ignore legacy context tables, and updated documentation and tests. The new warning test failed before the fix and passes afterward; make check and make test pass.

## History

- 2026-12-03T19:47:47Z plan-loop → planning
- 2026-12-03T19:47:51Z plan-loop: changed difficulty, acceptance criteria
- 2026-12-03T19:48:01Z plan-loop planning → cold-read
- 2026-12-03T19:49:22Z plan-loop: changed dependencies, description
- 2026-12-03T19:50:18Z plan-loop cold-read → to-approve
- 2026-12-03T19:50:23Z plan-loop: renumbered from TASK-DKJWTQ
- 2026-12-03T22:48:11Z human: changed owner
- 2026-12-03T22:48:11Z human to-approve → todo
- 2026-12-06T15:23:53Z friendly-jade-jay todo → doing
- 2026-12-06T15:26:04Z friendly-jade-jay: wrote the plan
- 2026-12-06T15:26:32Z friendly-jade-jay: changed notes
- 2026-12-06T15:31:48Z friendly-jade-jay: changed owner, summary
- 2026-12-06T15:31:48Z friendly-jade-jay doing → review
- 2026-12-06T15:37:29Z brisk-ebony-urchin: changed notes; ticked acceptance criteria
- 2026-12-06T15:37:29Z brisk-ebony-urchin review → done
