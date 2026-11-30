---
title: Resume a planning session once the person has answered its questions
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10158
created: 2026-11-30
moved_from: TASK-ARCYSD
---

## Description

Part of the planning loop (`epic:plan-loop`). A planning session that needs the person stops with outcome `questions`. The review page (a separate ticket) stores the answers in the record as `answers`, a list of strings in the same order as `questions`. This ticket makes `scripts/plan_loop.py run` continue that same Claude session, so the planner keeps what it learnt.

An answered record has a non-empty `answers` and `discuss` not true. At the start of `run`, before claiming, take the oldest answered record in `var/plan-loop/` (by file modification time). If there is one, resume it and claim nothing: in the record's `cwd`, run the words of `AGENT_COMMAND`, then `--resume <session> -p <text>`, with the same environment as a new session. A missing `cwd` is an error naming the record. The text is a fixed template in the script: each question followed by its answer, then "finish planning and rewrite the record without `answers`". Then validate the record as `run` does after a new session; it must no longer have the key `answers`. A run resumes at most one record.

A refused record keeps its answers, so the next `run` resumes the same session again; that is accepted, since a refusal stops `--loop`.

`validate_record` accepts the optional fields `answers` (same length as `questions`) and `discuss` (boolean). Records with `discuss: true` wait for the person to join by hand, so the loop leaves them alone.

Out of scope: the review page that writes `answers` and `discuss`, and joining a session by hand.

## Acceptance Criteria

- [x] `tests/test_plan_loop.py::TestPlanLoopResume::test_answered_session_resumes_first`: with one unowned `to-plan` ticket and one answered record, `run` starts the agent once, in the record's `cwd`, with `--resume <session>` and `CHITTY_ACTOR=plan-loop`, claims no ticket, and exits 0 once the agent rewrites a valid record. Property (Hypothesis) on the pure function `resume_prompt(questions, answers)`: for any non-empty, equal-length lists, its text holds each question followed by its answer, in order.
- [x] `tests/test_plan_loop.py::TestPlanLoopResume::test_resumed_session_must_rewrite_record`: after a resumed session, a record that still has the key `answers` is refused (non-zero exit naming the ticket and record path). Property (Hypothesis): `validate_record` refuses any `answers` whose length differs from `questions`.
- [x] `tests/test_plan_loop.py::TestPlanLoopResume::test_discuss_is_never_resumed`: a record with `answers` and `discuss: true` is not resumed; `run` claims a new ticket instead.

## Plan

Validate optional answers and discuss fields; select the oldest eligible record before claiming, resume its session in its recorded worktree, and validate the rewritten record. Add integration and property tests for selection, refusal and prompt ordering.

## Notes

Baseline verification: with the original runner and a stub resume_prompt, the resume, rewrite, ordering and answer-length tests failed; the discuss exclusion test passed on the original runner because it never resumed any record.

Reviewed:
1: pass - make check passed; baseline pytest TestPlanLoopResume failed resume-first and prompt-order (wrong cwd and substring not found).
2: pass - make check passed; baseline pytest TestPlanLoopResume failed rewrite refusal and answer-length validation (ticket missing from stderr; ValueError not raised).
3: pass - make check passed; removing the discuss exclusion in a temporary worktree made test_discuss_is_never_resumed fail (planning count 0 != 1).

## Summary

Resume the oldest answered planning record before claiming a ticket, validate optional fields and require the resumed agent to rewrite the record without answers. Integration and property tests pass; make check passed.

## History

- 2026-11-30T21:38:03Z vivid-khaki-otter → planning
- 2026-11-30T21:38:56Z vivid-khaki-otter planning → cold-read
- 2026-11-30T21:40:53Z vivid-khaki-otter: changed description, acceptance criteria
- 2026-11-30T21:42:06Z vivid-khaki-otter: changed acceptance criteria
- 2026-11-30T21:42:38Z vivid-khaki-otter cold-read → planning
- 2026-11-30T21:42:40Z vivid-khaki-otter planning → todo
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-ARCYSD
- 2026-11-30T22:36:59Z eager-teal-marten todo → doing
- 2026-11-30T22:41:05Z eager-teal-marten: wrote the plan
- 2026-11-30T22:45:18Z eager-teal-marten: changed notes, summary
- 2026-11-30T22:47:28Z eager-teal-marten doing → review
- 2026-11-30T22:53:41Z friendly-amber-wren: changed notes; ticked acceptance criteria
- 2026-11-30T22:53:41Z friendly-amber-wren review → done
