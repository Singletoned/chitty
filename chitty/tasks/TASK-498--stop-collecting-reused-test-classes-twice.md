---
title: Stop collecting reused test classes twice
status: to-approve
labels:
  - epic:TASK-10152
owner: plan-loop
created: 2026-11-21
---

## Description

`make check` takes about two minutes of wall time, so agents hit the 120-second shell timeout (seen on `TASK-482`). Part of that time is waste: 110 of the 1536 collected tests are copies of other tests, about 280 of the suite's 1600 seconds when run one after another (`make check` report `20261202T000602Z-check-91e39faa8-*.xml` in `.git/chitty/test-runs/`).

The copies come from reusing a test class for its fixtures. A subclass inherits and reruns every test of its parent, and importing a `Test*` class into another module makes pytest collect it there too:

- `TestRunContinue` (`tests/test_run_continue.py`) is subclassed in `tests/test_run_repair_mode.py`, `tests/test_repair_requires_work.py` and `tests/test_run_repair_on_branch.py`. Its 9 tests run 7 times.
- `TestRunClaimsOnBranch` (`tests/test_run_claims_on_branch.py`) is subclassed in `tests/test_run_errors_on_branch.py`.
- `TestLeaveDoingClean` (`tests/test_leave_doing_clean.py`) is subclassed in `tests/test_fix_since_review.py`.
- `TestProvisionalPreflight` (`tests/test_provisional_preflight.py`) is subclassed in `tests/test_provisional_link_guard.py` and imported for its helpers in `tests/test_provisional_preflight_errors.py`.

Fix: move each class's `setUp` and helpers into a base class with no tests, as `ReviewMergeTestCase` in `tests/test_review_merge.py` does, and make the original class and the reusing classes inherit from that base. Afterwards each reusing class keeps only the `test_*` methods it defines itself, and every test that exists today runs exactly once. For example, `TestRunRepairOnBranch` inherits from the new base, not from `TestRunContinue`; the `prepare_main_setup()` call in its `setUp` is fixture for its own tests, not a variant of `TestRunContinue`'s.

Guard against it coming back: add a pure function `duplicate_test_runs(items)` to `tests/support.py`. It takes `(node ID, test function)` pairs and returns, for each function collected under more than one node ID, the list of those node IDs in input order; groups are ordered by the first appearance of their function. Call it from a `pytest_collection_modifyitems` hook in a new `tests/conftest.py`, using `getattr(item.obj, "__func__", item.obj)` as the function, and raise `pytest.UsageError` naming every group when any exist. Tests generated as separate functions (for example in `tests/test_review_rebase_session.py`) are distinct functions and stay allowed.

Out of scope: speeding up or deleting slow tests (`TASK-10168`), moving slow tests out of `make check` (`TASK-593`), and changing agent shell timeouts.

## Acceptance Criteria

- [ ] `uv run pytest -q tests/test_duplicate_test_runs.py::TestDuplicateTestRuns` passes: a Hypothesis property test that, for lists of `(node ID, function)` pairs with unique node IDs and functions drawn from a small pool, `duplicate_test_runs` returns exactly one group per function seen more than once, each group holding all that function's node IDs in input order, groups ordered by first appearance of their function, and nothing else (so it returns an empty list when every function is distinct).
- [ ] `uv run pytest --collect-only -q tests` exits 0 with the `tests/conftest.py` hook in place, and fails naming the duplicate node IDs if any reusing class is pointed back at its original `Test*` class.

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
