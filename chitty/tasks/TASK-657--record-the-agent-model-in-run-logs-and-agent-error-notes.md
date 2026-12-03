---
title: Record the agent model in run logs and agent error notes
status: done
labels:
  - epic:TASK-10153
created: 2026-11-24
---

## Description

When agent stalls jumped from about none a day to several a day from 2026-11-20 (TASK-370, 391, 393, 467 and others), finding the cause took a manual search of `~/.pi/agent/sessions/*/*.jsonl`: work sessions had moved from `gpt-6-luna` to `gpt-6.1-terra`. Neither the run log (`.git/chitty/run/<ID>-<stamp>.log`) nor the runner error note says which agent or model ran. Record both.

Change, in `src/chitty/run.py`:

- Add a pure function `session_model(session: Sequence[str]) -> str | None` that returns the model a session argv selects. Walk the words once: `--model` followed by another word selects that next word, whatever it is; a word starting `--model=` with text after `=` selects that text; the last selection wins; a trailing `--model` or an empty `--model=` selects nothing and does not clear an earlier selection; `None` when nothing is selected. This matches how `_model_arguments` recognises an explicit model.
- In `_run_session`, before starting each session, write one line to the run log: `chitty run session <n>: agent <executable>, model <model>`, where `<n>` is `continuations + 1` in `_agent_sessions` (pass it to `_run_session`), `<executable>` is the session argv's first word (already resolved to an absolute path) and `<model>` is `session_model(session)` or `agent default` when it returns `None`. Write it before `_run_agent` takes its offset, so it does not appear in the stalled-session output tail.
- Runner error notes for the `agent` phase (`_runner_error_note`, called from `_record_ticket_error`) gain a line `Model: <model>` after the `Log:` line, with the same `<model>` text as the log line for the agent's first session. Give `_runner_error_note` a `model: str | None` parameter; `_record_ticket_error` passes the stored model only when `phase == "agent"` and it has been computed, else `None`, and the line is written only when it is not `None`. Notes for other phases (`setup`, `check`, `landing`, and so on) are unchanged. Update `tests/test_property_runner_error_note.py`, which calls `_runner_error_note` with four arguments. Compute it once in `_run_ticket_with_log`, just before `_agent_sessions`, from the resolved `agent_command`, `arguments` and `_model_arguments` for the session mode (continued sessions use the same command and mode, so the same model), and store the text (`session_model(...)` or `agent default`) as `context["model"]`; it then also reaches `error_reporter`.

Out of scope: asking a stalled agent why it stopped and stopping sooner (TASK-10263 and TASK-10262), grouping errors by model in `chitty summary` (TASK-10264, backlog), and the `AgentStartFailed` message printed when a work agent commits nothing (no note is written).

Property tool: Hypothesis.

## Acceptance Criteria

- [ ] A Hypothesis property test `tests/test_session_model.py::test_session_model_is_last_model_option` draws a list of words that never start with `--model`, then inserts any number of `--model X` pairs and `--model=X` words at drawn positions, with each `X` non-empty and not starting with `--`. It asserts `session_model` returns the `X` of the last one by position, and `None` when none was inserted.
- [ ] `tests/test_run_continue.py::test_run_log_names_agent_and_model`: with `work_model = "test/model-a"` added to the `runner` fixture's `chitty.toml` and a fake agent that finishes on its continued session (`FINISH_WHEN_CONTINUED`), the single run log under `.git/chitty/run/` contains `chitty run session 1: agent <fake-agent path>, model test/model-a` and the same line for session 2, where the path is `runner.bindir / "fake-agent"` resolved with `.resolve()`.
- [ ] `tests/test_run_continue.py::test_stall_note_names_model`: with `work_model = "test/model-a"` and a fake agent that never changes the ticket (`NO_CHANGE`), the ticket ends in `error` and its `Runner error (agent):` note contains a line `Model: test/model-a`; with no `work_model` set it contains `Model: agent default`.

## Plan

Add a single-pass session model parser and property tests, log each numbered session before agent execution, and propagate the first agent session model into agent-phase error notes. Exercise continuation and stall behavior with fake agents, then run formatting, checks and tests.

## Notes

### 2026-12-03T11:41:48Z witty-pearl-lapwing

Decided: rebase and final stop-reason sessions also get session log lines -> number rebase as 1 and the stop-reason session as the next session, because each starts a distinct agent session.

### 2026-12-03T11:44:14Z witty-pearl-lapwing

Before the fix, the continuation log test and both stall-note variants failed because model information was absent; all three pass after the change.

### 2026-12-03T11:57:24Z vivid-hazel-adder

Reviewed:
1: pass - `make test` passes the Hypothesis property; on the merge base `pytest -q tests/test_session_model.py` fails to import the absent `session_model`.
2: pass - `make test` passes the continuation log test; on the merge base `pytest -q tests/test_run_continue.py::test_run_log_names_agent_and_model` fails because the log is empty.
3: pass - `make test` passes both stall-note variants; on the merge base `pytest -q tests/test_run_continue.py::test_stall_note_names_model` fails both variants because the model line is absent. `make check` also passes.

## Summary

Run logs now name each session executable and model; agent error notes and error reporter context include the selected model. Added property and runner tests. make check and make test pass.

## History

- 2026-11-24T22:21:21Z zesty-coral-newt → backlog
- 2026-11-24T22:21:21Z zesty-coral-newt: changed notes
- 2026-11-30T20:29:57Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:52Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:08Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T07:46:41Z plan-loop: changed owner
- 2026-12-03T07:46:41Z plan-loop to-plan → planning
- 2026-12-03T07:48:26Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T07:48:26Z plan-loop planning → cold-read
- 2026-12-03T07:49:03Z plan-loop: changed description
- 2026-12-03T07:50:05Z plan-loop: changed description, acceptance criteria
- 2026-12-03T07:50:05Z plan-loop cold-read → planning
- 2026-12-03T07:50:08Z plan-loop: changed acceptance criteria
- 2026-12-03T07:50:30Z plan-loop planning → cold-read
- 2026-12-03T07:51:49Z plan-loop: changed description
- 2026-12-03T07:51:49Z plan-loop cold-read → planning
- 2026-12-03T07:51:52Z plan-loop planning → cold-read
- 2026-12-03T07:51:59Z plan-loop: changed description
- 2026-12-03T07:51:59Z plan-loop cold-read → planning
- 2026-12-03T07:52:01Z plan-loop planning → cold-read
- 2026-12-03T07:52:07Z plan-loop cold-read → to-approve
- 2026-12-03T11:37:51Z human: changed owner
- 2026-12-03T11:37:51Z human to-approve → todo
- 2026-12-03T11:39:13Z witty-pearl-lapwing todo → doing
- 2026-12-03T11:41:36Z witty-pearl-lapwing: wrote the plan
- 2026-12-03T11:41:48Z witty-pearl-lapwing: changed notes
- 2026-12-03T11:44:14Z witty-pearl-lapwing: changed notes
- 2026-12-03T11:48:53Z witty-pearl-lapwing: changed summary
- 2026-12-03T11:51:08Z witty-pearl-lapwing doing → review
- 2026-12-03T11:57:24Z vivid-hazel-adder: changed notes
- 2026-12-03T11:57:24Z vivid-hazel-adder review → done
