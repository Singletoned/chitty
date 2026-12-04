---
title: 'Add `scripts/plan_loop.py serve`: a page to approve, drop or answer planned tickets'
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10158
  - TASK-10159
created: 2026-11-30
moved_from: TASK-CJXTJX
---

## Description

Part of the planning loop (`epic:plan-loop`). The person wants to scan every planned ticket quickly in a simple web page, not a Markdown table or `chitty show`, and act on each one.

`scripts/plan_loop.py serve` finds the main checkout and `var/plan-loop/` as `run` does, from the current directory, and starts a Python standard-library HTTP server bound to `127.0.0.1`. Port: environment variable `PLAN_LOOP_PORT` (an invalid value fails at startup), otherwise a free port chosen by the operating system. It prints the URL and flushes it.

`GET /` shows one card per record in `var/plan-loop/`, grouped by outcome (`questions` first, then `ready`, then `drop`). Each card: ID and title (title and status from `chitty show <ID> --json`; `render_page` takes those as a dict from ID to that JSON), the record's summary, what changed and why, the cold-read line, the questions with an answer box each, and the resume command to copy. Plain HTML and inline CSS, readable at phone width, no JavaScript framework and no tables. Buttons are ordinary forms that POST and redirect back to `/#<ID>`:

- **Approve** (shown only for `to-approve` tickets; the server checks the status itself and returns 409 otherwise): `chitty edit <ID> -s todo --owner '' --human` in the main checkout, then delete the record. `--human` is needed because the loop claimed the ticket as actor `plan-loop`.
- **Drop**: `chitty edit <ID> -s dropped --summary <record summary> --human`, then delete the record.
- **Send answers**: store `answers` in the record; the loop then resumes the session.
- **Needs conversation**: set `discuss: true`; the loop leaves it for the person to join by hand.

A failed Chitty command returns its error text with status 409 and leaves the record. Make `render_page(records, tickets) -> str` a pure function so tests can call it.

Out of scope: login or remote access (local only), editing ticket text on the page, removing worktrees.

## Acceptance Criteria

- [x] `tests/test_plan_loop.py::TestPlanLoopPage::test_page_shows_every_record`: `render_page` returns HTML with, for every record, the ticket ID and title, its status, `outcome`, `summary`, `changes`, `cold_read`, each question with an answer field, the command `scripts/plan_loop.py resume <ID>`, and an Approve button only when the ticket is `to-approve`; record text is HTML-escaped (property test with Hypothesis over record text).
- [x] `tests/test_plan_loop.py::TestPlanLoopPage::test_approve_and_drop`: against `serve` started in a temporary repository (the test reads the URL it prints), `POST /tickets/<ID>/approve` on a `to-approve` ticket moves it to `todo` with no owner and deletes its record; `POST /tickets/<ID>/drop` on a `planning` ticket owned by `plan-loop` moves it to `dropped` with the record's `summary` as its Summary and deletes the record; approving a ticket that is not `to-approve` returns 409 and changes nothing.
- [x] `tests/test_plan_loop.py::TestPlanLoopPage::test_answer_and_discuss`: `POST /tickets/<ID>/answers` with fields `answer-1` … `answer-N`, one per question, stores them in the record as `answers` in question order, and a missing or blank field returns 400 and stores nothing; `POST /tickets/<ID>/discuss` sets `discuss: true`; neither changes the ticket.

## Plan

Strengthen the existing page tests to verify every field within its own card, rejected approval leaves the ticket unchanged, and both invalid answer submissions leave the record unchanged. Verify the tests against targeted fault injections, then run the project checks.

## Notes

Review failed (tests): The required tests do not verify several specified behaviours; fault injections demonstrate all three still pass with those behaviours broken. `make check` passes (1481 tests); in a temporary merge-base worktree with the branch tests and an empty renderer stub, `pytest -q tests/test_plan_loop.py::TestPlanLoopPage` failed all three tests, as expected without the implementation.
1: fail - Strengthen `test_page_shows_every_record` to check each field on each card, including independently escaped record text and the correct card's Approve button. In a temporary worktree, removing the Summary field entirely still produced `1 passed` for `pytest -q tests/test_plan_loop.py::TestPlanLoopPage::test_page_shows_every_record`.
2: fail - Assert the ticket itself is unchanged after rejected approval, not only that the record remains. In a temporary worktree, changing the ticket summary before returning 409 still produced `1 passed` for `pytest -q tests/test_plan_loop.py::TestPlanLoopPage::test_approve_and_drop`.
3: fail - Assert the record is unchanged after a blank answer as well as after a missing answer. In a temporary worktree, writing blank answers into the record before returning 400 still produced `1 passed` for `pytest -q tests/test_plan_loop.py::TestPlanLoopPage::test_answer_and_discuss`.

Fault injection verification: removing the Summary field, changing a ticket before rejecting approval, and writing blank answers before returning 400 each made its corresponding strengthened test fail. All three pass with the implementation restored.

Reviewed: make check passed (1481 tests). In a temporary merge-base worktree, applying the branch tests with an empty renderer stub and no server implementation made all three page tests fail.
1: pass - test_page_shows_every_record checks escaped fields, questions and approval per card; it fails against the empty renderer (substring not found).
2: pass - test_approve_and_drop checks both transitions and unchanged rejected approval; without serve it fails with unknown URL.
3: pass - test_answer_and_discuss checks ordered answers, both invalid requests and unchanged ticket; without serve it fails with unknown URL.

## Summary

Added the planning review page and HTTP actions; strengthened card-specific rendering and rejected-request tests after review. All three review fault injections fail as expected; make check passes.

## History

- 2026-11-30T21:38:20Z vivid-khaki-otter → planning
- 2026-11-30T21:38:58Z vivid-khaki-otter planning → cold-read
- 2026-11-30T21:41:12Z vivid-khaki-otter: changed description, acceptance criteria
- 2026-11-30T21:42:41Z vivid-khaki-otter cold-read → planning
- 2026-11-30T21:42:43Z vivid-khaki-otter planning → todo
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-CJXTJX
- 2026-11-30T22:56:56Z upbeat-jade-yellowhammer todo → doing
- 2026-11-30T22:59:21Z upbeat-jade-yellowhammer: wrote the plan
- 2026-11-30T23:05:33Z upbeat-jade-yellowhammer: changed summary
- 2026-11-30T23:07:49Z upbeat-jade-yellowhammer doing → review
- 2026-11-30T23:14:14Z vivid-dusky-vole: changed acceptance criteria, notes
- 2026-11-30T23:14:14Z vivid-dusky-vole review → doing
- 2026-11-30T23:17:40Z tidy-zinc-zander: wrote the plan
- 2026-11-30T23:20:54Z tidy-zinc-zander: changed notes, summary
- 2026-11-30T23:23:05Z tidy-zinc-zander doing → review
- 2026-11-30T23:28:53Z eager-bronze-toad: changed notes; ticked acceptance criteria
- 2026-11-30T23:28:53Z eager-bronze-toad review → done
