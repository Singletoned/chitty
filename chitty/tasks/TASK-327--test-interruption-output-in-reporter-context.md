---
title: Test interruption output in reporter context
status: done
labels:
  - epic:TASK-10153
  - test
created: 2026-11-13
---

## Description

When a person interrupts an agent, the runner already passes the agent's earlier output to `error_reporter`. `report_error` in `src/chitty/run.py` reads the agent log named in `context["log"]` and adds its last lines as `log_tail` (added in commit `ae2a80575`). A reproduction on 2026-12-01 confirmed it: an agent that printed a marker before `SIGINT` had the marker in `log_tail`. No test pins this behaviour, so a change could lose it without anyone noticing.

Extend `tests/test_run_error_reporter.py::TestRunErrorReporter::test_interrupted_agent_calls_reporter`:

- In the interrupting agent script, add `print('INTERRUPT_MARKER', flush=True)` before the `os.kill` line. The flush matters: `SIGINT` ends the process before buffered output is written.
- After the existing assertions, add `self.assertIn("INTERRUPT_MARKER", json.loads(context)["log_tail"])`.

No property test: this covers one fixed external process, with no pure core to test.

Out of scope: changing `src/chitty/run.py`; interruptions during setup, check or rebase.

## Acceptance Criteria

- [x] Regression test (passes on current code): `tests/test_run_error_reporter.py::TestRunErrorReporter::test_interrupted_agent_calls_reporter` asserts that `INTERRUPT_MARKER`, printed by the agent before `SIGINT`, is in the reporter context's `log_tail`.

## Plan

Extend the existing interruption test with flushed agent output and assert that the reporter receives it in log_tail; run the focused test and project checks.

## Notes

### 2026-12-02T12:51:28Z honest-russet-dormouse

Reviewed:
1: pass - `.venv/bin/python -m pytest -q tests/test_run_error_reporter.py::TestRunErrorReporter::test_interrupted_agent_calls_reporter` passed; the regression test checks the flushed marker in `log_tail`.

## Summary

Extended the interruption regression test to check flushed agent output reaches the reporter log tail. Focused test and make check pass.

## History

- 2026-11-13T23:27:58Z mellow-umber-lapwing → backlog
- 2026-11-13T23:28:30Z mellow-umber-lapwing: changed description
- 2026-11-30T20:31:21Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:12Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:56Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:12:07Z plan-loop: changed owner
- 2026-12-01T23:12:07Z plan-loop to-plan → planning
- 2026-12-01T23:12:55Z plan-loop: changed title, labels, description, acceptance criteria
- 2026-12-01T23:12:55Z plan-loop planning → cold-read
- 2026-12-01T23:13:31Z plan-loop: changed description, acceptance criteria
- 2026-12-01T23:13:31Z plan-loop cold-read → to-approve
- 2026-12-02T11:08:21Z human: changed owner
- 2026-12-02T11:08:21Z human to-approve → todo
- 2026-12-02T12:40:06Z eager-zinc-toad todo → doing
- 2026-12-02T12:42:33Z eager-zinc-toad: wrote the plan
- 2026-12-02T12:45:01Z eager-zinc-toad: changed summary
- 2026-12-02T12:47:26Z eager-zinc-toad doing → review
- 2026-12-02T12:51:28Z honest-russet-dormouse: changed notes; ticked acceptance criteria
- 2026-12-02T12:51:28Z honest-russet-dormouse review → done
