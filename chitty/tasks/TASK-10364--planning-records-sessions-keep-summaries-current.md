---
title: 'Planning records: sessions keep summaries current'
status: done
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10358
  - TASK-10351
created: 2026-12-05
moved_from: TASK-X78Z55
---

## Description

After `TASK-10358`, records say the problem, the solution and why. Two gaps remain: a resumed session can leave those fields describing the plan as it was before the person's answers or feedback, and old records (`TASK-10358` defines them) still show a **Summary**. Have sessions keep their summary current. Code in `src/chitty/planning.py`.

- `needs_resume(record)` is true when the record is not marked `discuss` and has answers, feedback, or is old. So `chitty run --mode plan` resumes each old record once, the page shows it as "Waiting for the planner" (`TASK-10351`), and `waiting_count` leaves it out while the planner has it. An old record marked `discuss` keeps its buttons and **Summary**, as now.
- `resume_prompt(questions, answers, feedback)` (a missing `answers` is an empty list, a missing `feedback` is `None`): the question and answer pairs and the feedback as `TASK-10351` builds them; when there are neither, the line "Only rewrite the record: do not change the ticket or land anything."; then always the closing line "Finish planning, then rewrite the record without `answers`, `feedback` or `summary`, with `problem`, `solution` and `why` matching the ticket as it is now." `resume_answered` passes the record's values.
- `check_resumed_record` also refuses a resumed record that still has `summary`, with "summary not replaced".

Out of scope: other record fields; removing old-record support (once no record has `summary`).

## Acceptance Criteria

- [ ] Update `tests/test_planning.py::test_needs_resume` (from `TASK-10351`), a property test with Hypothesis whose record generator also draws old records: `needs_resume` is true exactly when the record is not marked `discuss` and has answers, feedback, or is old.
- [ ] Update `tests/test_planning.py::test_resume_prompt_feedback` (from `TASK-10351`): for generated questions, answers and feedback, `resume_prompt` contains every answer and the feedback when given, ends with the new closing line, and contains the only-rewrite line exactly when there are no answers and no feedback.
- [ ] Update `tests/test_planning.py::test_check_resumed_record`: a resumed record that still has `summary` is refused with "summary not replaced".

## Plan

Extend the existing property tests for legacy records and resume prompts, verify they fail before the fix, then update resume selection, instructions and validation. Run formatting and checks, commit, and hand off for review.

## Notes

### 2026-12-05T11:41:50Z plucky-lilac-newt

Before the fix, the updated resume selection, prompt and validation tests each failed against the original implementation.

### 2026-12-05T11:47:31Z kind-zinc-ibis

Reviewed: Changes meet the criteria; make check and tests/test_planning.py pass (45 tests).
1: pass - test_needs_resume passes; with branch tests on the merge base it fails for a legacy summary record (False instead of True). The legacy page and waiting count test also passes.
2: pass - test_resume_prompt_feedback passes; on the merge base it fails for the missing only-rewrite instruction and old closing line.
3: pass - test_check_resumed_record passes; on the merge base it fails because a retained summary does not raise ValueError.

## Summary

Legacy records now resume for rewriting unless marked discuss; resume prompts request current details and validation rejects retained summaries. Verified with make check and make test (1657 passed).

## History

- 2026-12-05T09:37:15Z witty-silver-jay → planning
- 2026-12-05T09:37:30Z witty-silver-jay planning → cold-read
- 2026-12-05T09:38:54Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T09:38:54Z witty-silver-jay cold-read → planning
- 2026-12-05T09:39:02Z witty-silver-jay planning → todo
- 2026-12-05T09:39:07Z witty-silver-jay: renumbered from TASK-X78Z55
- 2026-12-05T09:58:58Z witty-silver-jay: changed priority
- 2026-12-05T11:36:28Z plucky-lilac-newt todo → doing
- 2026-12-05T11:38:48Z plucky-lilac-newt: wrote the plan
- 2026-12-05T11:41:50Z plucky-lilac-newt: changed notes, summary
- 2026-12-05T11:43:38Z plucky-lilac-newt: changed owner
- 2026-12-05T11:43:38Z plucky-lilac-newt doing → review
- 2026-12-05T11:47:31Z kind-zinc-ibis: changed notes
- 2026-12-05T11:47:31Z kind-zinc-ibis review → done
