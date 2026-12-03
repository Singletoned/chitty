---
title: Ask a stalled agent why it stopped and note the reason
status: done
labels:
  - epic:TASK-10153
depends_on:
  - TASK-10263
created: 2026-12-03
moved_from: TASK-C6T5YQ
---

## Description

When `chitty run` stops a stalled agent, the error note holds only the tail of its last session, and the agent's last words are often vague ("I cannot substantiate a ticket defect or external blocker"). Ask the agent directly why it stopped and put its answer in the note.

Change, in `src/chitty/run.py`:

- Add a pure function `stop_reason(output: str) -> str | None`: the stripped text after `Stopped because:` on the last line of `output` (split on `"\n"` only, not `splitlines()`) whose stripped form starts with `Stopped because:`; `None` when no line does or that text is empty.
- In `_agent_sessions`, in work and review mode, when `continuation_step` says `stop` and the selected command accepts `{prompt}` (split today's combined `or` check at the stop into two branches), run one more continued session (`-c` appended, as today) whose prompt, from a new function beside `continuation_prompt`, asks the agent to stop working and end its reply with a single line `Stopped because: <reason>. Next step: <the first concrete step it would take next>`.
- If that session changes the ticket status, return the new status as any other session would. Otherwise raise the stall error as today, using that session's output for the tail, with a line `Stopped because: <reason>` (from `stop_reason`, or `(not given)` when it returns `None`) straight after the error's first line (extend `stalled_agent_message`). If that session itself fails or times out, its error propagates as for any session.
- The existing handling of the stall error is unchanged: a work agent that committed nothing during the run still gets `AgentStartFailed` (ticket left at its selected status, reason only in that message on stderr); otherwise the ticket goes to `error` with the note.
- A command without `{prompt}` is not asked and keeps stopping after its first session, as today.

Existing tests in `tests/test_run_continue.py` that count invocations of a stalled agent (`test_unchanged_ticket_is_continued_once_then_fails`, `test_stall_without_commits_stops_and_leaves_todo`, `test_notes_are_not_progress`, `test_amended_commit_is_not_progress`) each see one more invocation: 3 for the first three and 4 for `test_amended_commit_is_not_progress`. Also describe the reason session in `docs/plan/next-action-and-runner.md` beside the continuation rule. Test names and counts here assume TASK-10263 has landed.

Out of scope: changing the continuation cap (TASK-10263), recording the model (TASK-657).

Property tool: Hypothesis.

## Acceptance Criteria

- [x] A Hypothesis property test `tests/test_stop_reason.py::test_stop_reason_is_last_marked_line` draws a list of lines without `\n` or `\r` (some starting, after optional spaces, with `Stopped because:`), joins them with `\n`, and asserts `stop_reason` returns the stripped text after the marker on the last such line, or `None` when there is no such line or that text is empty.
- [x] `tests/test_run_continue.py::test_stalled_agent_is_asked_why_it_stopped`: a fake agent built with `runner.write_fake` (whose template commits each session) that never changes the ticket, and prints `Stopped because: no fixture. Next step: add one` when it has a prompt (`len(sys.argv) > 3`) containing `Stopped because:` (`sys.argv[3]`), ends `doing → error` after 3 invocations; the last invocation ends with `-c` and its prompt contains `Stopped because:`; the ticket's `Runner error (agent):` note contains `Stopped because: no fixture. Next step: add one`.
- [x] `tests/test_run_continue.py::test_stall_reason_not_given`: a `runner.write_fake` agent that never changes the ticket and prints nothing ends in `error` with a note containing `Stopped because: (not given)`. Regression test: `tests/test_run_continue.py::test_command_without_prompt_is_not_continued` still sees 1 invocation.

## Plan

Add focused property and runner tests, verify they fail, then add a final continued reason session and parser, document the rule, and run formatting and checks.

## Notes

### 2026-12-03T10:23:42Z jolly-khaki-puffin

Before the fix, the new runner tests failed on two invocations and missing reason; the property test failed to import stop_reason.

### 2026-12-03T10:35:43Z youthful-jade-quail

Reviewed: focused tests pass; inspected the complete diff.
1: pass - pytest tests/test_stop_reason.py passes; on merge base the same test fails to import stop_reason.
2: pass - pytest tests/test_run_continue.py::test_stalled_agent_is_asked_why_it_stopped passes; on merge base it fails with 2 invocations rather than 3.
3: pass - pytest tests/test_run_continue.py passes, including both named tests; on merge base test_stall_reason_not_given fails because the note lacks the fallback reason.

## Summary

Added a final continued session asking stalled agents for a reason and next step, with parsing, error reporting, tests, and runner documentation. make check and make test pass.

## History

- 2026-12-03T07:48:52Z plan-loop → planning
- 2026-12-03T07:49:01Z plan-loop planning → cold-read
- 2026-12-03T07:50:25Z plan-loop: changed description, acceptance criteria
- 2026-12-03T07:50:25Z plan-loop cold-read → planning
- 2026-12-03T07:50:28Z plan-loop planning → cold-read
- 2026-12-03T07:51:27Z plan-loop: changed description
- 2026-12-03T07:51:27Z plan-loop cold-read → planning
- 2026-12-03T07:51:30Z plan-loop planning → cold-read
- 2026-12-03T07:52:11Z plan-loop cold-read → to-approve
- 2026-12-03T07:52:14Z plan-loop: renumbered from TASK-C6T5YQ
- 2026-12-03T09:50:47Z human: changed owner
- 2026-12-03T09:50:47Z human to-approve → todo
- 2026-12-03T10:19:41Z jolly-khaki-puffin todo → doing
- 2026-12-03T10:22:08Z jolly-khaki-puffin: wrote the plan
- 2026-12-03T10:23:42Z jolly-khaki-puffin: changed notes
- 2026-12-03T10:29:13Z jolly-khaki-puffin: changed summary
- 2026-12-03T10:31:19Z jolly-khaki-puffin doing → review
- 2026-12-03T10:35:43Z youthful-jade-quail: changed notes; ticked acceptance criteria
- 2026-12-03T10:35:43Z youthful-jade-quail review → done
