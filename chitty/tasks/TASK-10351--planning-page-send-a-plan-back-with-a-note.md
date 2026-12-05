---
title: "Planning page: send a plan back with a note"
status: todo
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10356
  - TASK-10353
created: 2026-12-05
moved_from: TASK-AQJX4S
---

## Description

On the planning page the person can only answer the planner's own questions, approve, drop, send to backlog, or mark a ticket for conversation. They cannot tell the planner what is wrong with a plan and have it re-planned.

Add a **Send back** form to every card (`src/chitty/page.py`): a required text box and a button, posting to `/tickets/<ID>/feedback`. The handler reads the text with `feedback_from_form(body)`, a pure function returning the stripped text or `None` when blank, and saves it as `feedback` in the record; `None` gets `400`. The next `chitty run --mode plan` resumes that session first, as it does for answers. The ticket's status does not change.

Changes in `src/chitty/planning.py`:

- `validate_record` accepts an optional `feedback` string, refused when blank.
- `needs_resume` is true when the record has answers or feedback, and is not marked `discuss`.
- `resume_prompt(questions, answers, feedback)`: the question and answer pairs, then "The person sent this plan back:" and the feedback when there is feedback, then always "Finish planning and rewrite the record without `answers` or `feedback`." Update every caller.
- `check_resumed_record` refuses a record that still has `feedback`, with "feedback not removed".

A card whose record needs resuming shows "Waiting for the planner" instead of its buttons, so an approve cannot discard pending answers or feedback. A record marked `discuss` does not need resuming, so its card keeps its buttons.

Out of scope: editing the ticket from the page.

## Acceptance Criteria

- [ ] New test `tests/test_planning.py::test_needs_resume`, a property test with Hypothesis over generated records: `needs_resume` is true exactly when the record has answers or feedback and is not marked `discuss`.
- [ ] New test `tests/test_planning.py::test_resume_prompt_feedback`: for generated questions, answers and feedback, `resume_prompt` contains every answer, contains the feedback when given, and ends with the closing line.
- [ ] Update `tests/test_planning.py::test_check_resumed_record` (moved from `tests/test_plan_loop.py`): a resumed record that still has `feedback` is refused with "feedback not removed"; and `validate_record` refuses a blank `feedback`.
- [ ] New test `tests/test_planning.py::test_feedback_form_and_waiting_card`: `feedback_from_form` returns the text for a non-blank `feedback` field and `None` for a blank or missing one; `render_page` shows "Waiting for the planner" and no buttons for a record with feedback, and buttons for one marked `discuss`.

## History

- 2026-12-05T08:47:59Z witty-silver-jay → planning
- 2026-12-05T08:48:53Z witty-silver-jay planning → cold-read
- 2026-12-05T08:52:47Z witty-silver-jay: changed dependencies, description, acceptance criteria
- 2026-12-05T08:52:47Z witty-silver-jay cold-read → planning
- 2026-12-05T08:53:24Z witty-silver-jay planning → cold-read
- 2026-12-05T08:54:38Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:56:22Z witty-silver-jay cold-read → planning
- 2026-12-05T08:56:26Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-AQJX4S
- 2026-12-05T09:58:28Z witty-silver-jay: changed priority
