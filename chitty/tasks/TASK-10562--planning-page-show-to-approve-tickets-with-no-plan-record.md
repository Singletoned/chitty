---
title: 'Planning page: show to-approve tickets with no plan record'
status: done
labels:
  - bug
priority: high
created: 2026-12-19
moved_from: TASK-BPP66D
---

## Description

`chitty serve` builds its main page (`GET /` in `src/chitty/page.py`) only from plan records, `<ID>.yaml` in the plan directory (`plan_directory` in `src/chitty/planning.py`). Only the plan loop writes records. A ticket planned by hand reaches `to-approve` with no record, so the page never shows it, while `chitty next` counts it among those "to approve". TASK-10492 waited unseen for a week this way.

Change the page so that it also shows every `to-approve` ticket that has no record:

- Each such ticket gets a card showing its title and the ticket itself (description and criteria), ranked among the record cards by the same order.
- The card has only Approve, Back to backlog and Drop buttons. Questions, feedback and "Needs conversation" resume a plan-loop session, which these tickets do not have.
- `POST /tickets/<ID>/approve`, `/backlog` and `/drop` work for such a ticket while it is `to-approve`, with the same ticket edits as for a record. In place of the planner's summary, Drop gives the summary `Dropped from the planning page` and Back to backlog leaves no note.
- The other actions still answer 404 for a ticket with no record. Tickets with a record behave as now.

Why the page and not a generated record: a record needs a plan session and worktree (`session`, `cwd`) and the planner's `problem`, `solution`, `why`, `changes` and `cold_read`. A hand-planned ticket has none of these, and the plan loop is not running when a person plans by hand.

Out of scope: `planning` and `cold-read` tickets with no record (someone is still planning them), and the `/review` page.

## Acceptance Criteria

- [ ] `tests/test_planning.py::test_page_shows_unrecorded_to_approve`: a property test (Hypothesis) requests `GET /` from the served page, after generating tickets in various statuses and ranks, some with valid records and some without. The page has one card for each ticket with a record and a waiting status, plus each `to-approve` ticket without one, and no others, in the order `render_page` already uses (rank, then tickets waiting, then ID). Each card without a record shows the ticket's title, description and acceptance criteria and has Approve, Back to backlog and Drop buttons, with no questions, feedback or "Needs conversation" controls.
- [ ] `tests/test_planning.py::test_unrecorded_ticket_actions`: for a `to-approve` ticket with an owner and no record, a POST of approve moves it to `todo`, backlog moves it to `backlog` with no owner and no new note, and drop moves it to `dropped` with summary `Dropped from the planning page`. The same three POSTs for a `todo` ticket with no record change nothing and return an error; POSTs of `answers`, `feedback` and `discuss` for a record-less ticket return 404.
- [ ] Regression tests: the existing page tests in `tests/test_planning.py` pass, including `test_page_ticket_actions`, `test_page_shows_every_record`, `test_page_hides_tickets_not_waiting` and `test_render_page_orders_cards_by_rank`.

## Plan

Include unrecorded approval tickets in the existing ranked page, render their limited actions, and allow those edits only while awaiting approval. Add served-page property and action tests, confirm failures before fixing, then run checks.

## Notes

### 2026-12-19T21:10:44Z able-violet-quail

Before the fix, the new page property failed for one unrecorded to-approve ticket, and all three action cases returned 404 instead of 200.

### 2026-12-19T21:15:28Z able-violet-quail

Decided: unrecorded approval cards use the Ready filter, because they are ready for the same approval decision and have no planner outcome.

### 2026-12-19T21:29:30Z brisk-pearl-lapwing

Reviewed: complete diff inspected; make check and make test passed (2187 tests, 769 subtests).
1: pass - served-page property passed; on the merge base, pytest test_page_shows_unrecorded_to_approve failed for [('to-approve', False, 0, 0)] with [] instead of ['TASK-1'].
2: pass - test_unrecorded_ticket_actions passed for all three actions. On the merge base, the test initially failed because the card was missing; bypassing that preliminary card assertion in the temporary detached worktree made all three action cases fail with 404 Not found instead of 200.
3: pass - make test passed the existing planning-page regression tests.

## Summary

The planning page ranks unrecorded approval tickets with recorded plans and offers their three applicable actions. Added served-page property and action coverage; make check, make test and the planning tests pass.

## History

- 2026-12-19T19:07:46Z tidy-yellow-vole → planning
- 2026-12-19T19:07:50Z tidy-yellow-vole planning → cold-read
- 2026-12-19T19:08:10Z tidy-yellow-vole: cold read
- 2026-12-19T19:08:10Z tidy-yellow-vole cold-read → planning
- 2026-12-19T19:08:23Z tidy-yellow-vole: changed acceptance criteria
- 2026-12-19T19:08:24Z tidy-yellow-vole planning → cold-read
- 2026-12-19T19:08:47Z tidy-yellow-vole: cold read
- 2026-12-19T19:08:47Z tidy-yellow-vole cold-read → planning
- 2026-12-19T19:08:56Z tidy-yellow-vole: changed description
- 2026-12-19T19:08:57Z tidy-yellow-vole: changed acceptance criteria
- 2026-12-19T19:08:58Z tidy-yellow-vole planning → cold-read
- 2026-12-19T19:09:14Z tidy-yellow-vole: cold read
- 2026-12-19T19:09:15Z tidy-yellow-vole cold-read → planning
- 2026-12-19T19:09:20Z tidy-yellow-vole: changed acceptance criteria
- 2026-12-19T19:09:21Z tidy-yellow-vole planning → cold-read
- 2026-12-19T19:09:41Z tidy-yellow-vole: cold read
- 2026-12-19T19:09:42Z tidy-yellow-vole cold-read → planning
- 2026-12-19T19:09:47Z tidy-yellow-vole planning → to-approve
- 2026-12-19T19:09:48Z tidy-yellow-vole: renumbered from TASK-BPP66D
- 2026-12-19T20:47:56Z human to-approve → todo
- 2026-12-19T21:05:14Z able-violet-quail todo → doing
- 2026-12-19T21:09:24Z able-violet-quail: ran work with agent_command
- 2026-12-19T21:09:40Z able-violet-quail: wrote the plan
- 2026-12-19T21:10:44Z able-violet-quail: changed notes
- 2026-12-19T21:15:28Z able-violet-quail: changed notes
- 2026-12-19T21:19:14Z able-violet-quail: changed owner, summary
- 2026-12-19T21:19:14Z able-violet-quail doing → review
- 2026-12-19T21:24:22Z brisk-pearl-lapwing: ran review with agent_command
- 2026-12-19T21:29:30Z brisk-pearl-lapwing: changed notes
- 2026-12-19T21:29:30Z brisk-pearl-lapwing review → done
