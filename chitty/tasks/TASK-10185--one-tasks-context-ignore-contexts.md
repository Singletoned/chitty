---
title: "One `tasks` context: ignore `[contexts]`"
status: planning
labels:
  - epic:TASK-262
  - needs-minor
owner: plan-loop
depends_on:
  - TASK-267
  - TASK-10182
  - TASK-10181
  - TASK-280
created: 2026-12-01
moved_from: TASK-R744JF
---

## Description

- Part of removing contexts (`TASK-262`), after `TASK-267` adds top-level `prefix` and `old_prefixes`.
- The repository has one configured context, named `tasks`, in `chitty/tasks/`, whatever `default_context` says. Its prefix and old prefixes are the ones `TASK-267` resolves (top-level, else the default context's table). Every `[contexts.*]` table is otherwise ignored, including `random_ids` and per-context `review`, and no longer validated beyond what `TASK-267` reads.
- So: new tickets go in `chitty/tasks/`, numbered as default-context tickets are today (`docs/plan/ids.md`). `chitty.toml`'s `review` applies to every ticket. `chitty add` never forces `backlog`, and `chitty edit` no longer refuses to take a `BACKLOG-` ticket out of `backlog`.
- Tickets in other directories under `chitty/` (`human/`, `backlog/`) keep their own IDs and the read and write rules from `TASK-266` and `TASK-280`. Their context name is still their directory name, so the rules that skip `chitty/human/` tickets in `chitty next` and `chitty run` (`stored.context == "human"` in `src/chitty/store.py` and `src/chitty/selection.py`) keep working.
- Simplest shape: `Repo.contexts()` returns only the `tasks` context and `Repo.context(name)` knows only `tasks`. Then change the remaining readers of `config.contexts` and `config.default_context` (`rg 'config\.contexts|default_context' src`): `review_required`, `add`, `new_id`, renumbering and `move` in `src/chitty/store.py`, plus `cli.py` and `inbox.py`. Leave `_add_missing_backlog_context`, `_add_missing_human_review` and `INITIAL_CONFIG` alone; `TASK-10184` removes them. `chitty move` stays until `TASK-10183`.
- Tests: keep `CONFIG` in `tests/support.py` as it is (its `[contexts.tasks]` still supplies the prefix). Delete tests of behaviour this removes: `random_ids` (`tests/test_backlog_context.py`), per-context `review`, and validation of non-default context tables in `tests/test_config.py`. Tests that need a `HUMAN-` or `BACKLOG-` ticket write its file in `chitty/human/` or `chitty/backlog/`.
- Update `docs/plan/config.md`, `docs/plan/layout.md` and `docs/plan/ids.md`.
- No property test: the change is fixed behaviour (one context), covered by the cases below and the existing suite.

## Acceptance Criteria

- [ ] New test `tests/test_single_context.py::TestSingleContext`: in a Git repository on `main` whose `chitty.toml` has `chitty_version` set to `CHITTY_VERSION`, `prefix = "WORK"`, `review = true`, `default_context = "backlog"`, a `[contexts.backlog]` table with `random_ids = true` and a `[contexts.other]` table with `review = false`, `chitty add x -d y` creates `chitty/tasks/WORK-1--x.md` with status `todo`, and `chitty edit WORK-1 -s done` is refused with `setting status done requires -s review first`. It fails today.
- [ ] New test `tests/test_single_context.py::TestBacklogTicketLeavesBacklog`: in the same repository, a file `chitty/backlog/BACKLOG-12345678--y.md` with status `backlog`, written by the test, can be moved with `chitty edit BACKLOG-12345678 -s todo`: it succeeds, the file stays at the same path with the same ID, and its status is `todo`. It fails today.
- [ ] Regression tests (must pass unchanged, apart from removing `-c` uses already done by `TASK-10182`): `tests/test_old_prefixes.py`, `tests/test_provisional_ids.py`, `tests/test_next.py`.

## Plan

Add failing single-context and backlog transition tests, simplify configuration and repository operations to one tasks context while preserving legacy ticket directories, update affected tests and design docs, then run formatting and checks.

## Notes

### 2026-12-03T16:17:54Z mellow-indigo-raven

Both new acceptance tests fail before the fix: configuration rejects the ignored contexts.other table for missing prefix.

### 2026-12-03T16:20:07Z mellow-indigo-raven

Acceptance criterion 3 contradicts the requested behavior. `tests/test_provisional_ids.py::test_move_provisional_off_main_then_promote_on_main` requires `human` to remain a configured move target, and `test_random_context_stays_numeric_off_main` requires random BACKLOG IDs; both conflict with a single `tasks` context and ignored `random_ids`. `tests/test_next.py::test_tie_breaks_across_contexts_by_task_id` creates its ALPHA ticket through the removed configured context. A trial implementation passed the two new acceptance tests but failed these three unchanged regressions (80 passed). Please decide whether criterion 3 should allow replacing/removing the obsolete tests while retaining coverage of provisional IDs and cross-directory selection. No implementation changes retained.

### 2026-12-03T16:20:14Z mellow-indigo-raven

Criterion 3 requires unchanged regression tests that contradict the requested behavior: `test_move_provisional_off_main_then_promote_on_main` requires a configured `human` move target, `test_random_context_stays_numeric_off_main` requires random backlog IDs, and `test_tie_breaks_across_contexts_by_task_id` creates a ticket in a configured `alpha` context. A trial implementation passed both new acceptance tests but failed these three unchanged tests (80 passed). Please decide whether to replace or remove those obsolete cases while retaining provisional-ID and cross-directory selection coverage. No implementation changes retained.

## History

- 2026-12-01T22:11:31Z plan-loop → planning
- 2026-12-01T22:11:46Z plan-loop: changed description
- 2026-12-01T22:12:02Z plan-loop planning → cold-read
- 2026-12-01T22:12:51Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:13:28Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-R744JF
- 2026-12-01T22:27:22Z human: changed owner
- 2026-12-01T22:27:22Z human to-approve → todo
- 2026-12-03T16:15:31Z mellow-indigo-raven todo → doing
- 2026-12-03T16:17:25Z mellow-indigo-raven: wrote the plan
- 2026-12-03T16:17:54Z mellow-indigo-raven: changed notes
- 2026-12-03T16:20:07Z mellow-indigo-raven: changed notes
- 2026-12-03T16:20:14Z mellow-indigo-raven: changed owner, notes
- 2026-12-03T16:20:14Z mellow-indigo-raven doing → to-plan
- 2026-12-03T19:34:28Z plan-loop: changed owner
- 2026-12-03T19:34:28Z plan-loop to-plan → planning
