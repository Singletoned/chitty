---
title: 'Runner stdin and cwd tests: assert on marker files'
status: done
created: 2026-12-03
---

## Description

Two runner tests pass whether or not the behaviour they name works. Their fake agent asserts inside itself, but a failed assertion and the expected stall both make the runner print `TASK-1 left at todo`.

In each test, make the fake agent write what it saw to a marker file in `next_repo.tmp` (outside the repository, so the worktree stays clean), and assert on that file from the test:

- `tests/test_next.py::test_run_inherits_stdin`: record what the agent read from stdin; expect `inherited input\n`. The runner may start the agent again after a stall, when stdin is empty, so write the marker only if it does not exist.
- `tests/test_next.py::test_run_adds_worktree_for_existing_branch_and_refuses_unbranched_review`: in its first half, record `os.getcwd()`; expect `next_repo.root / ".worktrees" / "task-1"`. Remove `EXPECTED_ROOT` and its save and restore. Assert before the second half runs the agent again.

Keep the other assertions. Change only these two tests. Fixed examples, not properties: each checks one fact about an external process.

## Acceptance Criteria

- [x] `tests/test_next.py::test_run_inherits_stdin` passes on unchanged source and fails when `_run_agent` in `src/chitty/run.py` temporarily gets `stdin=subprocess.DEVNULL`
- [x] `tests/test_next.py::test_run_adds_worktree_for_existing_branch_and_refuses_unbranched_review` passes on unchanged source and fails when `_run_session` in `src/chitty/run.py` temporarily passes `cwd=repo.root`

## Plan

Record stdin and working directory in external marker files, assert their contents in the two existing tests, then verify both tests against deliberate source mutations and restore the source before checks.

## Notes

### 2026-12-04T11:43:31Z able-coral-heron

Reviewed: Both marker assertions exercise the intended agent observations.
1: pass - `.venv/bin/pytest -q tests/test_next.py::test_run_inherits_stdin` passes; in a temporary merge-base worktree with the test changes, adding `stdin=subprocess.DEVNULL` fails with `assert '' == 'inherited input\n'`.
2: pass - `.venv/bin/pytest -q tests/test_next.py::test_run_adds_worktree_for_existing_branch_and_refuses_unbranched_review` passes; in the temporary worktree, changing `_run_session` to `cwd=repo.root` fails at the marker assertion with the repository root instead of `.worktrees/task-1`.

## Summary

Updated both runner tests to assert agent-observed stdin and working directory using external marker files. Both pass on unchanged source; each failed at its marker assertion under the specified runner mutation. make check passed.

## History

- 2026-12-03T10:37:30Z zesty-jade-newt → to-plan
- 2026-12-03T22:55:28Z plan-loop: changed owner
- 2026-12-03T22:55:28Z plan-loop to-plan → planning
- 2026-12-03T23:14:44Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T23:14:44Z plan-loop planning → cold-read
- 2026-12-03T23:18:08Z plan-loop cold-read → planning
- 2026-12-03T23:18:22Z plan-loop planning → to-approve
- 2026-12-04T08:58:50Z human: changed owner
- 2026-12-04T08:58:50Z human to-approve → todo
- 2026-12-04T11:34:53Z intrepid-khaki-falcon todo → doing
- 2026-12-04T11:36:50Z intrepid-khaki-falcon: wrote the plan
- 2026-12-04T11:37:58Z intrepid-khaki-falcon: changed summary
- 2026-12-04T11:39:38Z intrepid-khaki-falcon doing → review
- 2026-12-04T11:43:31Z able-coral-heron: changed notes; ticked acceptance criteria
- 2026-12-04T11:43:31Z able-coral-heron review → done
