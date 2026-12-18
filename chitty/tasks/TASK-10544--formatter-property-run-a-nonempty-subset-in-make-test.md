---
title: 'Formatter property: run a nonempty subset in `make test`'
status: done
created: 2026-12-17
moved_from: TASK-PHVRWZ
---

## Description

`tests/test_review_check.py::test_format_command_commits_exactly_what_it_changed`
checks that moving a ticket to `review` commits exactly the files the
configured `format_command` changed, as one `Format with` commit. It uses
`max_examples=examples(8)`, which is one example under the `check` profile that
`make test` uses. That one derandomised example is `autocommit=False,
subset=set()`: the formatter changes nothing, so the test passes even if the
store never makes the `Format with` commit (the code after
`commands.run_logged("format", ...)` in `src/chitty/store.py`). Only
`make thorough` reaches a nonempty subset.

Make `make test` always run this property with at least one nonempty subset,
for example with Hypothesis `@example` cases. Keep the generated examples.

Out of scope: other property tests, and the example-count scaling in
`tests/__init__.py`.

## Acceptance Criteria

- [x] With `TEST_TIER=check`, `tests/test_review_check.py::test_format_command_commits_exactly_what_it_changed` fails when the `Format with` commit in `src/chitty/store.py` is temporarily removed, and passes with it in place.

## Plan

Add an explicit nonempty Hypothesis example while retaining generated examples; verify the check-tier property fails with the formatter commit removed and passes restored, then run project checks.

## Notes

### 2026-12-18T02:51:03Z witty-yellow-zander

Mutation test: with the formatter commit removed, the check-tier property failed on the explicit nonempty example; after restoring it, the property passed.

### 2026-12-18T02:56:10Z kind-hazel-otter

Runner error (check): check exited with status 2; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10544`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10544-20261218025145971404Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-18T02:58:56Z upbeat-khaki-stoat

Triage: the review check failed only in `tests/test_land.py::test_land_waits_for_main_checkout_lock`, where the writer was still alive after the two-second post-landing join. The formatter property passed. `TASK-10557` covers the landing-lock test; retry review after that fix lands. No formatter change is indicated by this log.

### 2026-12-18T08:49:00Z brisk-khaki-eel

Retry review: the landing-lock test fix (TASK-10557) has landed on main.

### 2026-12-18T08:59:21Z quick-bronze-adder

Reviewed: Formatter property exercises nonempty changes in the check tier.
1: pass - `TEST_TIER=check .venv/bin/python -m pytest -q tests/test_review_check.py::test_format_command_commits_exactly_what_it_changed` passed; in a detached HEAD worktree, removing the formatter staging and commit block and running the same property with `TEST_TIER=check PYTHONPATH=src` failed on explicit example `autocommit=False, subset={0}` because `one.txt` remained uncommitted. `make check` and `make test` passed (2134 tests, 769 subtests).

### 2026-12-18T09:02:07Z quick-bronze-adder

Review failed (integration): after rebasing onto `main`, the landing check failed: landing check exited with status 2; output in `.chitty/check.log`

```text
E       assert 1 == 0
E        +  where 1 = <Result SystemExit(1)>.exit_code

/home/node/work/tests/conftest.py:68: AssertionError
=========================== short test summary info ============================
FAILED tests/test_next.py::test_run_overlaps_one_worker_and_one_reviewer - AssertionError: /tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/repo/chitty.toml
  /tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/data/chitty/inbox/repo
  /tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/repo/.gitignore
  /tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/repo/AGENTS.md
  /tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/repo/CLAUDE.md
  kept merged branch task-2: TASK-2 is review
  TASK-1 (Work): running check in .worktrees/task-1...
  Check passed; work agent is working on TASK-1...
  log: .git/chitty/run/TASK-1-20261218090030981423Z.log
  Error: agent failed before committing anything; TASK-1 left at todo: agent exited with status 1:
  kept merged branch task-2: TASK-2 is review
  TASK-2 (Review): running check in .worktrees/task-2...
  Check passed; review agent is working on TASK-2...
  log: .git/chitty/run/TASK-2-20261218090033411559Z.log
  Error: `git add --force -- chitty/tasks/TASK-1--work.md` failed in /tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/repo/.worktrees/task-1:
  fatal: Unable to create '/tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/repo/.git/worktrees/task-1/index.lock': File exists.

  Another git process seems to be running in this repository, e.g.
  an editor opened by 'git commit'. Please make sure all processes
  are terminated then try again. If it still fails, a git process
  may have crashed in this repository earlier:
  remove the file manually to continue.
  Traceback (most recent call last):
    File "/tmp/pytest-of-node/pytest-0/popen-gw4/test_run_overlaps_one_worker_a0/repo/bin/fake-agent", line 14, in <module>
      subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    File "/home/node/.local/share/uv/python/cpython-3.12.15-linux-aarch64-gnu/lib/python3.12/subprocess.py", line 571, in run
      raise CalledProcessError(retcode, process.args,
  subprocess.CalledProcessError: Command '['/home/node/work/.venv/bin/chitty', 'edit', 'TASK-1', '--status', 'blocked', '--note', 'worker finished']' returned non-zero exit status 1.


assert 1 == 0
 +  where 1 = <Result SystemExit(1)>.exit_code
1 failed, 2133 passed, 769 subtests passed in 132.70s (0:02:12)
make: *** [Makefile:33: test] Error 1
# exit 2
```

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10544`

### 2026-12-18T10:51:28Z rosy-hazel-puffin

The landing run failed in `tests/test_next.py::test_run_overlaps_one_worker_and_one_reviewer` after the suite passed in review: concurrent operations encountered `.git/worktrees/task-1/index.lock` while the fake worker edited TASK-1. Reported as Chitty suggestion `8efe26af6db543189d8988c86bd8c80c`; the full input and error are in the preceding review note. This is unrelated to the formatter property change.

### 2026-12-18T11:09:42Z brisk-khaki-eel

Retry review: the landing failure in `test_run_overlaps_one_worker_and_one_reviewer` was a real runner bug. While an agent ran, the idle check polled `git status` in its worktree, and status's index refresh held `index.lock`, so the agent's own `git add` failed at random. Fixed on `main` by the hotfix "Poll agent worktrees without taking the index lock" (`git --no-optional-locks status`, with `tests/test_run_activity_snapshot.py`). Branch rebased onto `main`; the formatter change itself was already reviewed and passed.

### 2026-12-18T11:16:37Z calm-zinc-falcon

Reviewed: The check-tier property exercises a nonempty formatter change.
1: pass - `TEST_TIER=check .venv/bin/python -m pytest -q tests/test_review_check.py::test_format_command_commits_exactly_what_it_changed` passed. In a detached HEAD worktree, removing the formatter staging and commit block and running the same test with `TEST_TIER=check PYTHONPATH=src` failed on explicit example `autocommit=False, subset={0}`, reporting that `one.txt` was changed. `make check` and `make test` passed (2144 tests, 769 subtests). The earlier integration failure was addressed by the main-branch index-lock hotfix noted above.

## Summary

The formatter property change is implemented and independently reviewed; its mutation test and check-tier test passed. Landing is blocked by an unrelated intermittent worker/reviewer index-lock collision in the integration suite. Fix the reported concurrency issue before retrying review and landing; retrying the flaky test alone would not resolve the defect.

## History

- 2026-12-17T20:20:50Z able-zinc-jay → backlog
- 2026-12-17T20:20:50Z able-zinc-jay: changed notes
- 2026-12-17T20:22:34Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-PHVRWZ
- 2026-12-17T20:30:51Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:22:28Z plan-loop: changed owner
- 2026-12-17T22:22:28Z plan-loop to-plan → planning
- 2026-12-17T22:36:54Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T22:36:56Z plan-loop: changed title
- 2026-12-17T22:36:57Z plan-loop planning → cold-read
- 2026-12-17T22:37:17Z plan-loop: cold read
- 2026-12-17T22:37:18Z plan-loop cold-read → planning
- 2026-12-17T22:37:28Z plan-loop planning → to-approve
- 2026-12-17T22:37:44Z plan-loop: changed owner
- 2026-12-17T23:15:14Z human to-approve → todo
- 2026-12-18T02:42:19Z witty-yellow-zander todo → doing
- 2026-12-18T02:46:53Z witty-yellow-zander: ran work with agent_command
- 2026-12-18T02:47:07Z witty-yellow-zander: wrote the plan
- 2026-12-18T02:51:03Z witty-yellow-zander: changed owner, notes, summary
- 2026-12-18T02:51:03Z witty-yellow-zander doing → review
- 2026-12-18T02:56:10Z kind-hazel-otter: changed notes
- 2026-12-18T02:56:10Z kind-hazel-otter review → error
- 2026-12-18T02:58:56Z upbeat-khaki-stoat: changed notes
- 2026-12-18T08:49:00Z brisk-khaki-eel: changed owner, notes
- 2026-12-18T08:49:00Z brisk-khaki-eel error → review
- 2026-12-18T08:54:11Z quick-bronze-adder: ran review with agent_command
- 2026-12-18T08:59:21Z quick-bronze-adder: changed notes; ticked acceptance criteria
- 2026-12-18T08:59:21Z quick-bronze-adder review → done
- 2026-12-18T09:02:07Z quick-bronze-adder: changed notes
- 2026-12-18T09:02:07Z quick-bronze-adder done → doing
- 2026-12-18T10:51:03Z rosy-hazel-puffin: ran work with agent_command
- 2026-12-18T10:51:28Z rosy-hazel-puffin: changed notes, summary
- 2026-12-18T10:51:28Z rosy-hazel-puffin doing → blocked
- 2026-12-18T11:09:42Z brisk-khaki-eel: changed owner, notes
- 2026-12-18T11:09:42Z brisk-khaki-eel blocked → review
- 2026-12-18T11:13:03Z calm-zinc-falcon: ran review with agent_command
- 2026-12-18T11:16:37Z calm-zinc-falcon: changed notes
- 2026-12-18T11:16:37Z calm-zinc-falcon review → done
