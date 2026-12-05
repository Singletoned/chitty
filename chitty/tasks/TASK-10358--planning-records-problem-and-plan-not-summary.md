---
title: "Planning records: problem and plan, not summary"
status: todo
labels:
  - epic:plan-loop
depends_on:
  - TASK-10356
  - TASK-10352
created: 2026-12-05
moved_from: TASK-VYEPYJ
---

## Description

On the planning page, a record's summary often leaves the person unsure whether it describes the problem or the fix. Split it into two fields so every card says both, in that order.

- Records replace `summary` with `problem` and `plan`, both required, non-blank strings. `problem` says what is wrong or missing today, without the fix. `plan` says what the ticket will change.
- In the prompt `src/chitty/plan_prompt.md`, replace the sentence describing `summary` with: "`problem` is 1–3 plain sentences on what is wrong or missing today, as a user of the code would see it; do not describe the fix. `plan` is 1–3 plain sentences on what the ticket changes." Update the list of required fields.
- The page (`render_page` in `src/chitty/page.py`) shows **Problem** then **Plan** where it showed **Summary**.
- Drop's `--summary` and the backlog note carry the problem, a blank line, then the plan.
- An old record is one with a non-blank `summary` and neither `problem` nor `plan`. It still loads, shows under **Summary**, and its summary is used where the problem and plan would be. Anything else is validated as a new record. Mark this with a comment to delete it once no record has `summary`.

Rewrite the `summary` cases in the moved record tests to match.

### Why?

- **Worth doing:** the page exists so the person can approve a plan without opening the ticket. On 2026-12-04 the person said the summaries made that hard: they often could not tell whether a summary described the problem or the fix. A plan they cannot judge from the card costs them a ticket read, or gets approved blind.
- **Two required fields, not better prompt wording:** a prompt instruction alone ("say the problem, then the fix") is cheaper, but nothing checks it and agents drift. Required fields make every record say both, and `validate_record` already rejects malformed records at the boundary, so a record that runs them together fails loudly when it is written, not when the person reads it.
- **Only these two:** this is the one confusion reported. Other fields (risks, scope) can follow when someone needs them.
- **Old records still load:** about a dozen tickets wait in `to-approve` with records written before this change. Without the fallback their cards would turn invalid and lose their buttons until each is re-planned by hand. The fallback is a few lines, marked for deletion.

Out of scope: other record fields.

## Acceptance Criteria

- [ ] Update `tests/test_planning.py::test_missing_or_invalid_record_fails_loudly`: a new record missing `problem` or `plan`, or with either blank, is refused; an old record (non-blank `summary`, neither new field) loads; a record with `summary` and only one of the new fields is refused.
- [ ] Update `tests/test_planning.py::test_edit_arguments`: for a new record, the drop `--summary` and the backlog note contain the problem, a blank line, then the plan.
- [ ] New test `tests/test_planning.py::test_page_shows_problem_then_plan`: a new record's card shows a **Problem** heading before a **Plan** heading, with their texts; an old record's card shows **Summary**.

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
