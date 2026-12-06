---
title: 'Cold-read checkout: find branch-only tickets'
status: done
created: 2026-12-06
moved_from: TASK-AXEAPZ
---

## Description

`chitty guide cold-read <ID>` and `chitty cold-read <ID>`, run in the main checkout, refuse a ticket that exists only on a branch: `Error: no task <ID> in <main>/chitty/tasks`. Every ticket added while planning lives only on its plan branch until it lands, so a reader started from main, as `.claude/agents/cold-reader.md` does, cannot read any new ticket. On 2026-12-06 a reader stopped on this error for a new ticket.

In `cold_read_checkout` in `src/chitty/store.py`, check `repo.exists(task_id)` first. When it is false, skip the `find_for_show` status check and go straight to the existing search of `repo.branch_changes(task_id)` for `cold-read` worktrees, which already lists branch copies when main has none. Keep the existing errors for several matches, and for zero matches when this checkout has a copy (`<ID> is <status> in this checkout, not cold-read; ...`). For zero matches with no copy here, raise `<ID> has no copy in this checkout and is not cold-read in any worktree; run this in the main checkout or where it is cold-read` (`branch_changes` only searches from main).

Out of scope: how `chitty show` and other commands treat branch-only tickets.

## Acceptance Criteria

- [x] Extend the Hypothesis test `tests/test_guide_cold_read.py::test_finds_plan_worktree` to also draw whether `main` has the ticket. When it does not, the ticket file is created only inside each worktree, never in the main checkout's working tree. Property: whenever exactly one worktree copy is `cold-read`, `chitty guide cold-read TASK-1` in the main checkout prints that worktree in its "Work in" line; with none, it exits 1 with the "is <status> in this checkout, not cold-read" error if main has a copy and the "has no copy in this checkout" error if not; with several, it names them all. Today it fails with `no task TASK-1` when main has no copy.

## Plan

Extend the worktree property test to cover tickets absent from main and confirm it fails; then allow cold-read checkout discovery without a local copy, verify the property and checks, and commit.

## Notes

### 2026-12-06T17:58:42Z honest-ebony-quail

Before the fix, the extended property failed for a branch-only cold-read ticket with Error: no task TASK-1, and for no matching copies with the wrong error. Initial test setup also exposed status creation restrictions; it now creates planning tickets before changing their status.

### 2026-12-06T18:09:30Z honest-fawn-badger

Reviewed: Branch-only cold-read discovery works; checks pass.
1: pass - `make check` and `.venv/bin/pytest tests/test_guide_cold_read.py -q` pass. In a temporary merge-base worktree with the updated test and `PYTHONPATH` pointing to its `src`, `pytest tests/test_guide_cold_read.py::test_finds_plan_worktree -q` fails for zero, one and multiple branch-only matches, including `Error: no task TASK-1`.

### 2026-12-06T18:11:11Z honest-fawn-badger

Review failed (integration): after rebasing onto `main`, the landing check failed: landing check exited with status 2; output in `.chitty/check.log`

```text
        (lock.logs / "wait").touch()
        command = [sys.executable, "-c", "from chitty.cli import cli; cli()", "run"]
        reviewers = [
            subprocess.Popen(
                [*command, "--mode", "review"],
                cwd=lock.root,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for _ in tickets
        ]
        try:
>           lock.wait_for(*(lock.logs / f"{ticket}.started" for ticket in tickets))

/home/node/work/tests/test_run_lock.py:276:
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = RunLock(tmp=PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0'), root=PosixPath('/tmp/...eviewers_take0/config'), logs=PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0/logs'))
paths = (PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0/logs/TASK-1.started'), PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0/logs/TASK-2.started'))

    def wait_for(self, *paths: Path) -> None:
        deadline = time.monotonic() + WAIT_SECONDS
        while not all(path.exists() for path in paths):
>           assert time.monotonic() < deadline, f"timed out waiting for {paths}"
E           AssertionError: timed out waiting for (PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0/logs/TASK-1.started'), PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0/logs/TASK-2.started'))
E           assert 668090.831184837 < 668090.779808345
E            +  where 668090.831184837 = <built-in function monotonic>()
E            +    where <built-in function monotonic> = time.monotonic

/home/node/work/tests/test_run_lock.py:87: AssertionError
=========================== short test summary info ============================
FAILED tests/test_run_lock.py::test_concurrent_reviewers_take_different_tickets - AssertionError: timed out waiting for (PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0/logs/TASK-1.started'), PosixPath('/tmp/pytest-of-node/pytest-0/popen-gw3/test_concurrent_reviewers_take0/logs/TASK-2.started'))
assert 668090.831184837 < 668090.779808345
 +  where 668090.831184837 = <built-in function monotonic>()
 +    where <built-in function monotonic> = time.monotonic
1 failed, 1772 passed, 757 subtests passed in 79.05s (0:01:19)
make: *** [Makefile:33: test] Error 1
# exit 2
```

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10383`

### 2026-12-06T18:16:37Z vivid-amber-adder

The Linux landing check timed out in the unrelated concurrent reviewer test; make check and the complete make test suite pass in this worktree (1773 passed). Reported the intermittent timeout separately; its cause is not established.

### 2026-12-06T18:23:24Z calm-silver-kestrel

Reviewed: Branch-only cold-read discovery meets the criterion. The previous Linux landing timeout was reported separately; the worker subsequently ran the full suite successfully locally.
1: pass - `make check` and `.venv/bin/pytest tests/test_guide_cold_read.py -q` pass. In a temporary merge-base worktree with the updated test applied, `PYTHONPATH=<merge-base>/src .venv/bin/pytest tests/test_guide_cold_read.py::test_finds_plan_worktree -q` failed with `Error: no task TASK-1`, including the no-copy error case.

## Summary

Cold-read checkout discovery handles branch-only tickets, with property coverage verified to fail before the fix. After the unrelated Linux landing timeout, make check and the full make test suite passed locally.

## History

- 2026-12-06T15:01:03Z plan-loop → planning
- 2026-12-06T15:01:12Z plan-loop planning → cold-read
- 2026-12-06T15:03:06Z plan-loop: changed description, acceptance criteria
- 2026-12-06T15:03:06Z plan-loop cold-read → planning
- 2026-12-06T15:03:13Z plan-loop: renumbered from TASK-AXEAPZ
- 2026-12-06T15:03:28Z plan-loop planning → to-approve
- 2026-12-06T17:28:43Z human: changed owner
- 2026-12-06T17:28:43Z human to-approve → todo
- 2026-12-06T17:55:16Z honest-ebony-quail todo → doing
- 2026-12-06T17:57:25Z honest-ebony-quail: wrote the plan
- 2026-12-06T17:58:42Z honest-ebony-quail: changed notes
- 2026-12-06T18:02:35Z honest-ebony-quail: changed summary
- 2026-12-06T18:04:32Z honest-ebony-quail: changed owner
- 2026-12-06T18:04:32Z honest-ebony-quail doing → review
- 2026-12-06T18:09:30Z honest-fawn-badger: changed notes; ticked acceptance criteria
- 2026-12-06T18:09:30Z honest-fawn-badger review → done
- 2026-12-06T18:11:11Z honest-fawn-badger: changed notes
- 2026-12-06T18:11:11Z honest-fawn-badger done → doing
- 2026-12-06T18:16:37Z vivid-amber-adder: changed notes, summary
- 2026-12-06T18:18:39Z vivid-amber-adder: changed owner
- 2026-12-06T18:18:39Z vivid-amber-adder doing → review
- 2026-12-06T18:23:24Z calm-silver-kestrel: changed notes
- 2026-12-06T18:23:24Z calm-silver-kestrel review → done
