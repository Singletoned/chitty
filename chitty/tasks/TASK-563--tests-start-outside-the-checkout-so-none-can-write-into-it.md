---
title: Tests start outside the checkout so none can write into it
status: todo
labels:
  - epic:TASK-10154
created: 2026-11-22
---

## Description

On 2026-11-21 a stray `chitty/tasks/TASK-3--three.md` appeared in the main checkout. `chitty run --loop` then stopped with `TASK-3 is used by more than one file`. The name matches the fixture in `tests/test_reference_isolation.py` (`add One`, `Two`, `Three` in a fresh repo), which was being written that morning. The file was never committed, so what wrote it cannot be proved now.

Tests can still reach the real repository. Pytest runs from the checkout, and Chitty finds its root by walking up from the working directory (`find_root` and `search_root` in `src/chitty/config.py`). `RepoTestCase` (`tests/support.py`) and the `repo` fixture (`tests/conftest.py`) remove `CHITTY_ROOT` but do not change directory. So a test that runs Chitty without `chdir` or `CHITTY_ROOT` acts on the real `chitty/`. Plain `unittest.TestCase` tests also keep any `CHITTY_ROOT` from the outer shell.

Change: add an autouse fixture in `tests/conftest.py` that, before every test (pytest functions and `unittest.TestCase` methods alike), changes directory to that test's `tmp_path` and removes `CHITTY_ROOT`. A test that forgets its own root then fails with "no `chitty.toml` ... in any parent" instead of writing into the checkout. Tests that set their own directory or `CHITTY_ROOT` (`CliTestCase`, the `cli` fixture) still do so after the fixture runs.

A trial run of the full suite with this fixture failed the same tests as without it (only tests that need prettier, which was not installed in the planning worktree).

Out of scope:

- Retrying a landing stopped by a dirty main checkout: that is TASK-679.
- Keeping `chitty run --loop` running after an error that no ticket owns.
- Detecting stray files left by planning or other agent sessions.

## Acceptance Criteria

- [ ] New test `tests/test_isolation.py::test_tests_start_outside_any_chitty_repo` (a pytest function) asserts that `search_root(Path.cwd())` returns `None` and that `CHITTY_ROOT` is not in `os.environ`. Evidence: with the fixture removed it fails, and with the fixture it passes even when run as `CHITTY_ROOT=$PWD pytest tests/test_isolation.py`.
- [ ] New test `tests/test_isolation.py::TestIsolation::test_unittest_tests_start_outside_any_chitty_repo` (a plain `unittest.TestCase`, not `RepoTestCase`) makes the same assertions, with the same evidence.
- [ ] `make check` and `make test` pass. No property test: this is one fixed fact about the test environment, with no varying input.

## History

- 2026-11-22T09:47:34Z friendly-jade-stoat → backlog
- 2026-11-22T09:47:35Z friendly-jade-stoat: changed notes
- 2026-11-25T20:45:00Z golden-coral-stoat: changed notes
- 2026-11-30T20:29:36Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:35Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:34Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:25:43Z plan-loop: changed owner
- 2026-12-02T14:25:43Z plan-loop to-plan → planning
- 2026-12-02T14:34:07Z plan-loop: replaced notes; changed title, owner, description, acceptance criteria
- 2026-12-02T14:34:07Z plan-loop planning → cold-read
- 2026-12-02T14:34:16Z plan-loop: changed owner, acceptance criteria
- 2026-12-02T14:35:11Z plan-loop: changed acceptance criteria
- 2026-12-02T14:35:11Z plan-loop cold-read → to-approve
- 2026-12-02T20:17:02Z plan-loop: changed acceptance criteria
- 2026-12-05T23:27:45Z human: changed owner
- 2026-12-05T23:27:45Z human to-approve → todo
