---
title: 'One `tasks` context: ignore `[contexts]`'
status: todo
labels:
  - epic:TASK-262
  - needs-minor
difficulty: medium
depends_on:
  - TASK-267
  - TASK-10182
  - TASK-10181
  - TASK-280
  - TASK-10295
created: 2026-12-01
moved_from: TASK-R744JF
---

## Description

- Part of removing contexts (`TASK-262`), after `TASK-267` (top-level `prefix`) and `TASK-10295` (readers see every ticket directory).
- The repository has one configured context, `tasks`, in `chitty/tasks/`, whatever `default_context` says. Its prefix and old prefixes are those `TASK-267` resolves: the top-level `prefix` and `old_prefixes` if `prefix` is set, else the ones in the `default_context` table. Everything else in `[contexts.*]` is ignored and not validated, including `random_ids`, per-context `review` and the other tables' prefixes.
- How: do it in `RepoConfig._resolve_prefixes` in `src/chitty/config.py`, on both of its paths (with and without a top-level `prefix`), so the loaded config always has `default_context == "tasks"` and `contexts == {"tasks": {prefix, old_prefixes}}`. Then `store.py`, `cli.py` and `inbox.py` need no change, and `chitty init` creates only `chitty/tasks/`. The dead `random_ids` and `review` code stays for `TASK-10296`. Raw files are not rewritten.
- Errors kept: with no top-level `prefix`, a missing `default_context`, one with no table, a bad or repeated prefix in its table, and `contexts` that is not a table. With `prefix` set, a bad or repeated `prefix` or `old_prefixes` entry. With `prefix` set, `default_context` and `contexts` are overwritten whatever they hold, so nothing in them is an error. Leave the unknown-key warnings as they are; `TASK-10296` stops them inside `[contexts.*]`.
- Results: new tickets go in `chitty/tasks/`; the top-level `review` applies to every ticket, so `HUMAN-` tickets in this repository need review too; `chitty add` never forces `backlog`; a `BACKLOG-` ticket can leave `backlog` in place.
- Tickets in `chitty/human/` and `chitty/backlog/` keep their IDs, with the rules of `TASK-266` and `TASK-280`: they can be shown, listed, edited and archived, and `chitty next` and `chitty run` never select them. To have one worked, file a `TASK-` ticket instead.
- Existing tests: a trial of this change failed tests only for these reasons. Any other failure is a defect in the change.
  - Tests of removed behaviour: delete them, or the cases and steps that need it. That is `random_ids` (all of `tests/test_backlog_context.py` except the plain `add` in a linked worktree), per-context `review`, rules about other context tables, `move` into another context, adding tickets to another context, and choosing between contexts in `next` (`test_tie_breaks_across_contexts_by_task_id`).
  - Tests that only set up a `HUMAN-` ticket through `repo.context("human")`, including the `store` fixtures of `tests/test_store.py` and `tests/test_check.py`: write the file with `ticket_file` from `tests/support.py`.
  - `tests/test_provisional_preflight.py`: the renumber plan no longer writes `HUMAN-` files; drop the `random_ids` line.
  - Expected text that lists the contexts or an unknown prefix: update it.
- Keep `CONFIG` in `tests/support.py`. Never edit this repository's `chitty.toml`.
- Update `docs/plan/config.md`, `docs/plan/layout.md`, `docs/plan/ids.md`, `docs/plan/principles.md`, `docs/plan/cli.md` (the random-ID words) and the `random_ids` paragraph in `README.md`.

## Acceptance Criteria

- [ ] New test `tests/test_single_context.py::test_one_tasks_context`: in a Git repository on `main` whose `chitty.toml` has `chitty_version` set to `CHITTY_VERSION`, `prefix = "WORK"`, `workflow = "runner"`, `autocommit = false`, `review = true`, `default_context = "backlog"`, a `[contexts.backlog]` table with only `random_ids = true`, and a `[contexts.other]` table with only `review = false`, `chitty add x -d y` creates `chitty/tasks/WORK-1--x.md` with status `todo`, and `chitty edit WORK-1 -s done` is refused with `setting status done requires -s review first`. It fails today (`contexts.other.prefix: Field required`).
- [ ] New test `tests/test_single_context.py::test_backlog_ticket_leaves_backlog`: in the same repository, a file `chitty/backlog/BACKLOG-12345678--y.md` with status `backlog`, written by the test, is moved by `chitty edit BACKLOG-12345678 -s todo`: the file stays at the same path with status `todo`. It fails today.
- [ ] Rewritten property `tests/test_config.py::test_top_level_prefix_resolution` (Hypothesis, keeping its generated `prefix`, `old_prefixes`, `default_context` and context tables): every config that should load has `default_context == "tasks"` and exactly one context, `tasks`, with the resolved prefix and old prefixes; every other config raises `ChittyError`, with validity as the description gives it. It fails today.
- [ ] Regression tests: `tests/test_old_prefixes.py` and `tests/test_unconfigured_directories.py` pass unchanged, and `make test` passes.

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
- 2026-12-03T19:47:45Z plan-loop: replaced notes; changed difficulty, dependencies, description, acceptance criteria; wrote the plan
- 2026-12-03T19:47:58Z plan-loop planning → cold-read
- 2026-12-03T19:48:12Z plan-loop: changed description
- 2026-12-03T19:49:19Z plan-loop: changed description
- 2026-12-03T19:49:29Z plan-loop: changed description
- 2026-12-03T19:50:03Z plan-loop: changed description
- 2026-12-03T19:50:03Z plan-loop cold-read → planning
- 2026-12-03T19:50:07Z plan-loop planning → cold-read
- 2026-12-03T19:50:11Z plan-loop cold-read → to-approve
- 2026-12-03T22:46:35Z human: changed owner
- 2026-12-03T22:46:35Z human to-approve → todo
