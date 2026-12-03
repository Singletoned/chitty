---
title: "Speed up slow tests: shared setup, pure logic, deletions"
status: planning
labels:
  - epic:TASK-10152
owner: plan-loop
depends_on:
  - TASK-10167
created: 2026-12-01
moved_from: TASK-YYMS94
---

## Description

Decided with the person, 2026-12-01: make the test suite faster at the root rather than only hiding slow tests from `make check` (`TASK-593`). Over the 40 `check` reports up to `20261201T143132Z-check-c479c6068.xml` in `.git/chitty/test-runs/`, the suite takes about 1632 s if run one after another. 184 tests have a median of at least 3 s and take about 920 s of that; the slowest is `tests.test_edit_human.TestHumanEdit.test_error_to_done_matrix` (28 s). Most slow tests drive `chitty run` against real Git repositories: `tests/test_next.py`, `tests/test_review_merge.py`, `tests/test_run_repair_mode.py`, `tests/test_repair_requires_work.py`, `tests/test_run_repair_on_branch.py` and `tests/test_review_rebase_session.py`.

Approaches the person named, to be split into one ticket each while planning:

- Share setup: let several tests use one Git repository built once (per class or module), or copy a prepared template, instead of each test building its own.
- Make setup itself faster (find first where the time goes: Git subprocesses, `chitty` subprocesses, fake agents, sleeps or timeouts).
- Refactor code so more logic is pure and can be tested without a repository, then replace slow integration tests with fast ones where they test the same rule.
- Delete tests that are slow and guard obscure corner cases, using the utility-against-time view (`TASK-10167`).

Start by measuring where the slowest tests spend their time, so each split-off ticket cites evidence.

## History

- 2026-12-01T15:09:35Z plan-loop → to-plan
- 2026-12-01T15:09:43Z plan-loop: changed dependencies, description
- 2026-12-01T15:09:49Z plan-loop: renumbered from TASK-YYMS94
- 2026-12-03T11:44:51Z plan-loop: changed owner
- 2026-12-03T11:44:51Z plan-loop to-plan → planning
