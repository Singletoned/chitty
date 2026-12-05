---
title: 'Planning records: problem, solution and why'
status: done
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10356
  - TASK-10352
created: 2026-12-05
moved_from: TASK-VYEPYJ
---

## Description

On the planning page, a record's summary often leaves the person unsure whether it describes the problem or the fix, and it rarely says why this fix or why the ticket is worth doing. The person (2026-12-05) wants every card to say three things, in this order: the problem, the solution, and why.

- Records replace `summary` with `problem`, `solution` and `why`, all required, non-blank strings. A new record must not have `summary`.
- In the prompt `src/chitty/plan_prompt.md`, replace the sentence describing `summary` with: "`problem` is 1–3 plain sentences on what is wrong or missing today, as a user of the code would see it; do not describe the fix. `solution` is 1–3 plain sentences on what the ticket changes. `why` is 1–3 plain sentences on why this solution, and why the ticket is worth doing: the benefit, and the main alternative you rejected." Update the list of required fields.
- The page (`render_page` in `src/chitty/page.py`, created by `TASK-10356`) shows **Problem**, **Solution** and **Why**, in that order, where it showed **Summary**.
- The drop action's `--summary` argument carries the problem, the solution and the why, separated by blank lines. The backlog note keeps its opening line, "Sent back to backlog from planning. Planner's summary:", followed by the same three texts.
- An old record is one with a non-blank `summary` and none of the keys `problem`, `solution` or `why`. It still loads, shows under **Summary**, and its summary is used where the three fields would be. Anything else is validated as a new record. A follow-up ticket has sessions rewrite old records.

Rewrite the `summary` cases in the moved record tests to match.

Out of scope: other record fields; updating records when sessions resume (follow-up ticket).

## Acceptance Criteria

- [x] Update `tests/test_planning.py::test_missing_or_invalid_record_fails_loudly`: a new record missing any of `problem`, `solution` or `why`, or with one blank, is refused; an old record (non-blank `summary`, none of the new fields) loads; a record with `summary` and some but not all new fields is refused.
- [x] Update `tests/test_planning.py::test_edit_arguments`: for a new record, the drop `--summary` and the backlog note contain the problem, the solution and the why in that order, separated by blank lines.
- [x] New test `tests/test_planning.py::test_page_shows_problem_solution_why`: a new record's card shows **Problem**, **Solution** and **Why** headings in that order, with their texts; an old record's card shows **Summary**.

## Plan

Strengthen the validation test with a valid new-record acceptance check; separate legacy, partial and new-record checks so each runs independently. Verify the tests against the merge base, then run checks and return for review.

## Notes

### 2026-12-05T10:48:54Z lively-indigo-adder

Regression tests for record versions, action arguments and page rendering failed against the original implementation before the fix.

### 2026-12-05T10:54:27Z able-indigo-raven

Review failed (tests): The invalid-record test passes against the old implementation because every new-format record is rejected for lacking `summary`; it therefore does not establish that missing or blank new fields are rejected. Add a valid new-record acceptance assertion (and keep the invalid cases), then verify the test fails against the merge base for the intended reason. Ensure the legacy and partial-field checks also execute independently of the new-record check.
1: fail - Applying the test diff to merge base `c90944d45` and running `.venv/bin/pytest -q tests/test_planning.py::test_missing_or_invalid_record_fails_loudly` passed; `test_record_versions` failed earlier at `check_new_record`, before reaching the partial-field checks. The branch tests pass, but this does not demonstrate the required validation tests detect the old behavior.
2: pass - Branch `pytest -q tests/test_planning.py` passed; the updated `test_edit_arguments` failed against the merge base with `KeyError: summary`.
3: pass - Branch `pytest -q tests/test_planning.py` passed; `test_page_shows_problem_solution_why` failed against the merge base with `KeyError: summary`.

### 2026-12-05T10:59:45Z plucky-white-ibis

On merge base c90944d45, the valid new-record assertion fails because summary is required; the independent legacy test passes and all three partial-field cases fail because no error is raised. All pass on this branch.

### 2026-12-05T11:05:26Z able-bronze-raven

Reviewed: Planning record validation, actions and rendering meet the criteria; make check passed.
1: pass - pytest -q tests/test_planning.py passed; with the test diff on merge base c90944d45, the valid new record failed validation and partial records failed to raise, while the legacy check passed.
2: pass - test_edit_arguments passed on the branch and failed on the merge base with KeyError: summary.
3: pass - test_page_shows_problem_solution_why passed on the branch and failed on the merge base with KeyError: summary.

## Summary

Planning records require problem, solution and why while legacy summaries remain readable. Strengthened validation tests after review; merge-base failures verified. make check and make test pass.

## History

- 2026-12-05T08:48:02Z witty-silver-jay → planning
- 2026-12-05T08:48:56Z witty-silver-jay planning → cold-read
- 2026-12-05T08:50:59Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:50:59Z witty-silver-jay cold-read → planning
- 2026-12-05T08:53:27Z witty-silver-jay planning → cold-read
- 2026-12-05T08:54:42Z witty-silver-jay: changed dependencies, description
- 2026-12-05T08:56:31Z witty-silver-jay cold-read → planning
- 2026-12-05T08:56:35Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-VYEPYJ
- 2026-12-05T09:25:48Z witty-silver-jay: changed description
- 2026-12-05T09:37:12Z witty-silver-jay: changed title, description, acceptance criteria
- 2026-12-05T09:37:12Z witty-silver-jay todo → planning
- 2026-12-05T09:37:21Z witty-silver-jay planning → cold-read
- 2026-12-05T09:38:51Z witty-silver-jay: changed description
- 2026-12-05T09:38:51Z witty-silver-jay cold-read → planning
- 2026-12-05T09:38:58Z witty-silver-jay planning → todo
- 2026-12-05T09:58:49Z witty-silver-jay: changed priority
- 2026-12-05T10:43:23Z lively-indigo-adder todo → doing
- 2026-12-05T10:45:28Z lively-indigo-adder: wrote the plan
- 2026-12-05T10:48:54Z lively-indigo-adder: changed notes, summary
- 2026-12-05T10:50:38Z lively-indigo-adder: changed owner
- 2026-12-05T10:50:38Z lively-indigo-adder doing → review
- 2026-12-05T10:54:27Z able-indigo-raven: changed acceptance criteria, notes
- 2026-12-05T10:54:27Z able-indigo-raven review → doing
- 2026-12-05T10:57:37Z plucky-white-ibis: wrote the plan
- 2026-12-05T10:59:45Z plucky-white-ibis: changed notes, summary
- 2026-12-05T11:01:35Z plucky-white-ibis: changed owner
- 2026-12-05T11:01:35Z plucky-white-ibis doing → review
- 2026-12-05T11:05:26Z able-bronze-raven: changed notes; ticked acceptance criteria
- 2026-12-05T11:05:26Z able-bronze-raven review → done
