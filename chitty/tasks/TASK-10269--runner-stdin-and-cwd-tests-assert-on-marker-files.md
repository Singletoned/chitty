---
title: "Runner stdin and cwd tests: assert on marker files"
status: todo
created: 2026-12-03
---

## Description

Two runner tests pass whether or not the behaviour they name works. Their fake agent asserts inside itself, but a failed assertion and the expected stall both make the runner print `TASK-1 left at todo`.

In each test, make the fake agent write what it saw to a marker file in `next_repo.tmp` (outside the repository, so the worktree stays clean), and assert on that file from the test:

- `tests/test_next.py::test_run_inherits_stdin`: record what the agent read from stdin; expect `inherited input\n`. The runner may start the agent again after a stall, when stdin is empty, so write the marker only if it does not exist.
- `tests/test_next.py::test_run_adds_worktree_for_existing_branch_and_refuses_unbranched_review`: in its first half, record `os.getcwd()`; expect `next_repo.root / ".worktrees" / "task-1"`. Remove `EXPECTED_ROOT` and its save and restore. Assert before the second half runs the agent again.

Keep the other assertions. Change only these two tests. Fixed examples, not properties: each checks one fact about an external process.

## Acceptance Criteria

- [ ] `tests/test_next.py::test_run_inherits_stdin` passes on unchanged source and fails when `_run_agent` in `src/chitty/run.py` temporarily gets `stdin=subprocess.DEVNULL`
- [ ] `tests/test_next.py::test_run_adds_worktree_for_existing_branch_and_refuses_unbranched_review` passes on unchanged source and fails when `_run_session` in `src/chitty/run.py` temporarily passes `cwd=repo.root`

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
