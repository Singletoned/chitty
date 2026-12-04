---
title: Run reused test setups once, as pytest fixtures
status: done
labels:
  - epic:pytest-style
priority: first
depends_on:
  - TASK-10193
  - TASK-10188
created: 2026-11-21
---

## Description

`make check` takes about two minutes of wall time, so agents hit the 120-second shell timeout (seen on `TASK-482`). Part of that time is waste: on 2026-12-02, 110 of about 1560 collected tests were copies of other tests, about 280 of the suite's 1600 seconds when run one after another.

The copies come from reusing a test class for its setup: a subclass reruns every test of its parent, and importing a `Test*` class into another module makes pytest collect it there too. `TestRunContinue`'s 9 tests run 7 times.

Fix, as the first class conversion in `epic:pytest-style`: rewrite the test classes in these 11 files as pytest test functions:

- `tests/test_run_continue.py`, `tests/test_run_repair_mode.py`, `tests/test_repair_requires_work.py`, `tests/test_run_repair_on_branch.py`
- `tests/test_run_claims_on_branch.py`, `tests/test_run_errors_on_branch.py`
- `tests/test_leave_doing_clean.py`, `tests/test_fix_since_review.py`
- `tests/test_provisional_preflight.py`, `tests/test_provisional_link_guard.py`, `tests/test_provisional_preflight_errors.py`

Turn each class's `setUp` and helpers into fixtures and plain functions built on the `cli` or `repo` fixture from `tests/conftest.py`. Put a fixture used by several of the files in `tests/conftest.py`. Each test that exists today then runs exactly once. The `prepare_main_setup()` call in `TestRunRepairOnBranch.setUp` is setup for that file's own tests only. `TestProvisionalPreflight` borrows the `git`, `init_git` and `commit` methods of `TestTicketIds` (`tests/test_ticket_ids.py`) through `SourceCopyErrorChecks`: add them to `tests/support.py` as plain functions taking the repository root (`git(root, *args)` returning stripped stdout, `init_git(root)`, `commit_all(root)`), for later conversions to reuse too. Leave `tests/test_ticket_ids.py` and `tests/test_source_copy_errors.py` unchanged.

Guard against copies coming back: add a pure function `duplicate_test_runs(items)` to `tests/support.py`. It takes `(node ID, key)` pairs, where a key is any hashable value, and returns, for each key seen with more than one node ID, the list of those node IDs in input order; groups are ordered by the first appearance of their key. Call it from a `pytest_collection_modifyitems` hook in `tests/conftest.py` with the key `(getattr(item.obj, "__func__", item.obj), item.name)`, and raise `pytest.UsageError` naming every group when any exist. A copied test has the same function and name; a parametrized test has one function but a different name for each parameter, so it stays allowed, as do tests generated as separate functions (for example in `tests/test_review_rebase_session.py`).

Out of scope: other test files (later tickets in `epic:pytest-style`) and slow tests (`TASK-10168`, `TASK-593`).

## Acceptance Criteria

- [x] `uv run pytest -q tests/test_duplicate_test_runs.py::test_duplicate_test_runs` passes: a Hypothesis property test that, for lists of `(node ID, key)` pairs with unique node IDs and keys drawn from a small pool, `duplicate_test_runs` returns exactly one group per key seen more than once, each group holding all that key's node IDs in input order, groups ordered by first appearance of their key, and nothing else (so it returns an empty list when every key is distinct).
- [x] Before editing, record `uv run pytest --collect-only -q tests | tail -1`. Afterwards the same command exits 0, collects 110 fewer tests plus 1 (the new guard test), and none of the 11 files defines a class. `printf 'from tests.test_run_continue import *\n' > tests/test_copy_probe.py; uv run pytest --collect-only -q tests; rm tests/test_copy_probe.py` fails with an error naming both node IDs of each copied test.

## Plan

Convert the 11 files to pytest functions in one pass, family by family, committing each family:

1. `tests/support.py`: `git(root, *args)`, `init_git(root)`, `commit_all(root)`, `duplicate_test_runs(items)`, and `ticket_file(...)` (the provisional files' `file` helper).
2. `tests/conftest.py`: fixtures `runner` (old `TestRunContinue.setUp` plus helpers), `claims` (old `TestRunClaimsOnBranch.setUp`) and `doing` (old `TestLeaveDoingClean.setUp`), each a small dataclass built on `cli`; the provisional files use `repo` plus the support functions. Environment and cwd changes go through `monkeypatch`.
3. Fresh-repository subtests in `test_repair_requires_work.py` become `pytest.mark.parametrize`; `test_repair_start_failure_stops_and_leaves_error` calls a shared helper instead of another test.
4. Guard hook in `conftest.py`, property test in `tests/test_duplicate_test_runs.py`, then collect-count and copy-probe checks.

## Notes

### 2026-12-02T16:33:34Z zesty-bronze-ibis

Baseline: uv run pytest --collect-only -q tests | tail -1: 1593 tests collected in 0.46s.

### 2026-12-02T16:34:01Z zesty-bronze-ibis

Decided: collection count -> remove all 116 current duplicate runs, expecting 1478 tests including the new guard, rather than exactly 110 fewer. A collection hook against the baseline found 33 duplicate groups containing 116 extra node IDs; the ticket count predates new tests. Each original test must still run exactly once.

### 2026-12-02T16:34:27Z zesty-bronze-ibis

This is too large for one safe work/review session: 11 modules span 1,412 lines and four independent inherited setup families (runner continuation/repair, branch claims/errors, leave-doing/review, and provisional preflight), plus a suite-wide collection hook. The repair-start test also calls another test as setup, and the repair-work test manually creates fresh test cases, so conversion needs more than mechanical dedenting. Split into one ticket per setup family, followed by a guard/property-test ticket depending on all four; preserve the file-specific repair setup. Baseline collection is 1,593; measuring function/name identity finds 116 extra runs in 33 groups, not 110, so a final count should be 1,478 including the guard test. No code was changed.

### 2026-12-02T17:18:32Z upbeat-coral-stoat

Baseline after rebasing onto main: uv run pytest --collect-only -q tests | tail -1 gives 1595 tests collected. A function/name collection hook finds 116 extra runs, all inside the 11 named files (none elsewhere). Decided: count target -> 1595 - 116 + 1 guard test + 3 = 1483, because the 4 fresh-repository subtests of test_repair_requires_work become one parametrized test with 4 cases (the pytest idiom for a fresh fixture per case); every existing test still runs exactly once.

### 2026-12-02T18:07:23Z quick-navy-yellowhammer

Reviewed: Converted setups preserve the original tests, and the collection guard catches copies.
1: pass - `uv run pytest -q tests/test_duplicate_test_runs.py::test_duplicate_test_runs` passes; in a temporary worktree, sorting each result group made that command fail for `[('00', 0), ('0', 0)]`.
2: pass - Baseline 1595; `uv run pytest --collect-only -q tests` collects 1483, consistent with the documented decision removing 116 duplicates and adding one guard plus three parametrized cases. No classes remain in the 11 files. The specified copy probe exits 4 and lists both IDs for all ten copied tests. `make check` passes with 1483 tests.

## Summary

Converted the 11 files to pytest functions. Shared fixtures `runner`, `claims` and `doing` live in `tests/conftest.py`. `git`, `init_git`, `commit_all`, `ticket_file` and `duplicate_test_runs` are in `tests/support.py`. The `pytest_collection_modifyitems` guard raises `pytest.UsageError` listing each copied test's node IDs.

Evidence:

1. `uv run pytest -q tests/test_duplicate_test_runs.py::test_duplicate_test_runs` passes. Without the change it fails on import because `duplicate_test_runs` did not exist. Mutation: sorting each group instead of keeping input order makes it fail.
2. Collection went from 1595 to 1483 (exit 0). That removes 116 duplicate runs, adds 1 guard test and adds 3 more because the 4 fresh-repository subtests in `test_repair_requires_work.py` are now `parametrize` cases (see notes). The ticket's "110" was measured before newer tests landed. No class is left in the 11 files, including `TestHasFixSince`, which became a function. The copy probe exits 4 and names both node IDs for all 10 copied tests.

Other changes:

- `test_repair_start_failure_stops_and_leaves_error` now calls the shared helper `fail_agent_on_branch` instead of another test.
- In `test_links`, the old subTest loop always skipped `stale=True`, so it is now a plain `check_refusal(repo, False)`.
- Environment and cwd changes now go through `monkeypatch`.

`make check` passes: 1483 passed.

## History

- 2026-11-21T07:58:02Z nimble-umber-gannet → backlog
- 2026-11-21T07:58:03Z nimble-umber-gannet: changed notes
- 2026-11-30T20:30:03Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:27Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:20Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T00:08:48Z plan-loop: changed owner
- 2026-12-02T00:08:48Z plan-loop to-plan → planning
- 2026-12-02T00:11:36Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T00:11:36Z plan-loop planning → cold-read
- 2026-12-02T00:12:50Z plan-loop: changed description, acceptance criteria
- 2026-12-02T00:12:50Z plan-loop cold-read → planning
- 2026-12-02T00:12:53Z plan-loop planning → to-approve
- 2026-12-02T11:50:34Z plan-loop: changed description
- 2026-12-02T11:50:34Z plan-loop to-approve → planning
- 2026-12-02T11:50:41Z plan-loop: changed title, labels, priority, dependencies, description, acceptance criteria
- 2026-12-02T11:50:50Z plan-loop: changed labels, acceptance criteria
- 2026-12-02T11:52:09Z plan-loop planning → cold-read
- 2026-12-02T11:53:42Z plan-loop: changed dependencies
- 2026-12-02T11:54:31Z plan-loop: changed description, acceptance criteria
- 2026-12-02T11:54:31Z plan-loop cold-read → planning
- 2026-12-02T11:56:32Z plan-loop planning → cold-read
- 2026-12-02T11:57:17Z plan-loop: changed description
- 2026-12-02T11:57:17Z plan-loop cold-read → planning
- 2026-12-02T11:57:20Z plan-loop planning → cold-read
- 2026-12-02T11:59:19Z plan-loop: changed acceptance criteria
- 2026-12-02T11:59:19Z plan-loop cold-read → planning
- 2026-12-02T11:59:22Z plan-loop planning → cold-read
- 2026-12-02T11:59:35Z plan-loop: changed description
- 2026-12-02T11:59:35Z plan-loop cold-read → planning
- 2026-12-02T11:59:39Z plan-loop planning → cold-read
- 2026-12-02T12:01:28Z plan-loop cold-read → planning
- 2026-12-02T12:01:30Z plan-loop planning → to-approve
- 2026-12-02T13:57:26Z human: changed owner
- 2026-12-02T13:57:26Z human to-approve → todo
- 2026-12-02T16:30:58Z zesty-bronze-ibis todo → doing
- 2026-12-02T16:33:34Z zesty-bronze-ibis: changed notes; wrote the plan
- 2026-12-02T16:34:01Z zesty-bronze-ibis: changed notes
- 2026-12-02T16:34:27Z zesty-bronze-ibis: changed owner, notes
- 2026-12-02T16:34:27Z zesty-bronze-ibis doing → to-plan
- 2026-12-02T17:17:46Z upbeat-coral-stoat to-plan → doing
- 2026-12-02T17:18:26Z upbeat-coral-stoat: wrote the plan
- 2026-12-02T17:18:32Z upbeat-coral-stoat: changed notes
- 2026-12-02T17:27:13Z upbeat-coral-stoat: changed summary
- 2026-12-02T17:27:13Z upbeat-coral-stoat doing → review
- 2026-12-02T18:07:23Z quick-navy-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-02T18:07:23Z quick-navy-yellowhammer review → done
