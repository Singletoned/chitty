---
title: Report a `chitty run --loop` stop to `error_reporter`
status: done
labels:
  - epic:TASK-10153
created: 2026-11-21
---

## Description

When a `chitty run --loop` stops, nothing outside its terminal says so. On 2026-11-20 both the work and review loops stopped at 17:48 and nobody noticed until a person looked. Each child `chitty run` now reports its own failures to `error_reporter` (`TASK-10061`, `TASK-10166`), but no report says the loop itself has stopped, and a child that fails outside its `run()` (for example while opening the repository or parsing its arguments) reports nothing at all. Report the stop, so the runner being down reaches the same queue (parent `TASK-10153`).

Change, in `src/chitty/run.py` and `src/chitty/cli.py`:

- `run_loop(repo: Repo, arguments)` takes the repository. The `run` command in `cli.py` passes `_repo(warn_setup_version=False)`. Update the existing callers in `tests/test_run_loop.py` and `tests/test_next.py` (`test_run_loop_forwards_every_mode`) to pass `Repo.open(self.root)`.
- When `run_loop` stops (the branch that prints `stopped · exit <code>`), it calls `report_error(repo, f"chitty run --loop stopped: exit {exit_code}", context)` before returning. `context` is `{"actor": actor(), "phase": "loop", "arguments": list(arguments), "exit_code": exit_code}`.
- A `KeyboardInterrupt` in the parent (a person pressing Ctrl-C) still escapes without a report; the code above is never reached.
- In `README.md`, add to the `error_reporter` paragraph that it also runs when `chitty run --loop` stops, with phase `loop` and context keys `arguments` and `exit_code`.

The child's own report and the stop report are separate facts (this ticket failed; the runner is down), so one failed attempt can give two reports.

Out of scope: failures of the loop parent itself (a missing `chitty` executable at startup, an `OSError` starting a child, the parent failing to open the repository), which stop it with an error in its terminal; desktop notifications or status files; keeping the loop going after a per-ticket failure (`TASK-454`, `TASK-563`, `TASK-679`, `TASK-497` cover the known cases).

No property test: one fixed code path; `loop_step` is already property-tested in `tests/test_property_run_outcome.py`.

## Acceptance Criteria

- [x] New `tests/test_run_loop.py::TestRunLoop::test_stop_reports_once`: with `chitty.run.report_error` and `chitty.run.Path.is_file` (returning `True`) patched, `chitty.run.subprocess.run` returning exit codes 0, `NO_NEXT_TICKET_EXIT`, then 2, and `chitty.run.time.sleep` patched, `run_loop(Repo.open(self.root), ("--mode", "work"))` returns 2 and `report_error` is called exactly once, with message `chitty run --loop stopped: exit 2` and a context whose `phase` is `loop`, `exit_code` is 2 and `arguments` is `["--mode", "work"]`.
- [x] Regression tests: every test in `tests/test_run_loop.py::TestRunLoop` (including `test_loop_runs_agent_then_waits_for_idle_work`, where Ctrl-C during the wait exits 130), `tests/test_next.py::TestNext::test_run_loop_forwards_every_mode`, and every test in `tests/test_run_error_reporter.py::TestRunErrorReporter` pass.

## Plan

Add the requested stop-report regression test and verify it fails, then pass the repository into the loop, report non-idle stops, update callers and documentation, and run formatting and checks.

## Notes

### 2026-12-02T16:53:37Z upbeat-umber-zander

The new stop-report test fails against the original implementation: run_loop takes one argument rather than the required repository and arguments.

### 2026-12-02T17:03:47Z golden-fawn-newt

Reviewed:
1: pass - test_stop_reports_once passes; applying the test to the merge base and running PYTHONPATH=<worktree>/src:<worktree> .venv/bin/python -m pytest -q tests/test_run_loop.py::TestRunLoop::test_stop_reports_once fails with TypeError: run_loop() takes 1 positional argument but 2 were given.
2: pass - .venv/bin/pytest -q tests/test_run_loop.py::TestRunLoop tests/test_next.py::TestNext::test_run_loop_forwards_every_mode tests/test_run_error_reporter.py::TestRunErrorReporter: 19 passed, 2 subtests passed.

## Summary

Loop stops now report their exit code and forwarded arguments; Ctrl-C remains unreported. The new stop test failed before the fix, and make check passes.

## History

- 2026-11-21T07:58:07Z nimble-umber-gannet → backlog
- 2026-11-21T07:58:08Z nimble-umber-gannet: changed notes
- 2026-11-30T20:29:48Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:32Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:25Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T00:15:39Z plan-loop: changed owner
- 2026-12-02T00:15:39Z plan-loop to-plan → planning
- 2026-12-02T00:16:30Z plan-loop: changed owner
- 2026-12-02T00:16:30Z plan-loop planning → to-plan
- 2026-12-02T11:42:43Z plan-loop: changed owner
- 2026-12-02T11:42:43Z plan-loop to-plan → planning
- 2026-12-02T11:44:02Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T11:44:02Z plan-loop planning → cold-read
- 2026-12-02T11:44:50Z plan-loop: changed description, acceptance criteria
- 2026-12-02T11:44:50Z plan-loop cold-read → planning
- 2026-12-02T11:44:56Z plan-loop planning → to-approve
- 2026-12-02T13:56:08Z human: changed owner
- 2026-12-02T13:56:08Z human to-approve → todo
- 2026-12-02T16:50:43Z upbeat-umber-zander todo → doing
- 2026-12-02T16:53:10Z upbeat-umber-zander: wrote the plan
- 2026-12-02T16:53:37Z upbeat-umber-zander: changed notes
- 2026-12-02T16:57:02Z upbeat-umber-zander: changed summary
- 2026-12-02T16:59:18Z upbeat-umber-zander doing → review
- 2026-12-02T17:03:47Z golden-fawn-newt: changed notes; ticked acceptance criteria
- 2026-12-02T17:03:47Z golden-fawn-newt review → done
