---
title: 'Dead `random_ids` and context `review` code: remove'
status: todo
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

- [ ] New test `tests/test_config.py::test_context_tables_are_ignored_silently`: loading a config with `prefix = "WORK"` and `[contexts.backlog]` containing `random_ids = true` and `colour = "red"` prints nothing to stderr. It fails today: stderr names `contexts.backlog.colour`.
- [ ] `rg 'random_ids|_random_number|review_required|random-ID' src` prints nothing. It prints matches today.
- [ ] Regression tests: `make check` and `make test` pass.

## History

- 2026-12-03T19:47:47Z plan-loop → planning
- 2026-12-03T19:47:51Z plan-loop: changed difficulty, acceptance criteria
- 2026-12-03T19:48:01Z plan-loop planning → cold-read
- 2026-12-03T19:49:22Z plan-loop: changed dependencies, description
- 2026-12-03T19:50:18Z plan-loop cold-read → to-approve
- 2026-12-03T19:50:23Z plan-loop: renumbered from TASK-DKJWTQ
- 2026-12-03T22:48:11Z human: changed owner
- 2026-12-03T22:48:11Z human to-approve → todo
