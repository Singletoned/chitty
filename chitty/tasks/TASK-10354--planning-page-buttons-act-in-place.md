---
title: "Planning page: buttons act in place"
status: done
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10356
created: 2026-12-05
moved_from: TASK-NDMNTJ
---

## Description

On the planning page (`chitty serve`), pressing a button waits several seconds, then reloads the page and jumps to the card's anchor. The person cannot tell what the press did, and cannot press anything else meanwhile.

Make every button act in place (code in `src/chitty/page.py`):

- A short script on the page sends each form with `fetch` instead of a page load. The card's buttons disable at once and the card shows what is happening, for example "Approving…".
- When the reply comes, the card stays where it is and shows the reply text in one line, inserted as text, not HTML. On success the card's buttons stay disabled; on an error they enable again.
- After an edit action, the server answers with `button_reply(action, task_id, error)`, a pure function returning `(status, text)` as plain text: with `error` `None`, `200` and "Approved: now `todo`", "Dropped", "Sent to backlog", "Answers sent: the loop resumes it next", or "Needs conversation: run `chitty join <ID>`"; with an error string, `409` and that string. The `400` for missing answers and `404` for bad paths stay as they are, as plain text. No more `303` redirects.
- Serve requests in threads (`ThreadingHTTPServer`) so presses on other cards are not held up.

The page script and threading have no automated test (a browser and live server are needed); the person checks them in the trial ticket. `button_reply` is the tested contract.

Out of scope: making edits faster (`TASK-10357`); new buttons.

## Acceptance Criteria

- [x] New test `tests/test_planning.py::test_button_reply`, a property test with Hypothesis over ticket IDs and non-empty error texts: for each action (`approve`, `drop`, `backlog`, `answers`, `discuss`) with no error, `button_reply` returns `200` and that action's line above, distinct per action, with the ticket ID only in the `discuss` line; with an error it returns `409` and the error text.

## Plan

Add a property-tested plain-text reply contract, update action handlers and existing HTTP expectations, then add per-card fetch feedback and a threaded server. Run formatting and checks, commit, and hand off for review.

## Notes

### 2026-12-05T11:09:29Z brisk-pearl-dormouse

Decided: the existing feedback action also needs an in-place success reply -> Feedback sent: the loop resumes it next, because feedback resumes planning just like answers.

### 2026-12-05T11:14:11Z brisk-pearl-dormouse

The new button reply property test failed before implementation because button_reply did not exist; it passes after implementation. The existing Markdown injection test needed updating to permit the page script while still rejecting injected script.

### 2026-12-05T11:21:28Z eager-lilac-newt

Reviewed: The reply contract and implementation meet the ticket; browser and threading behavior remain for the specified trial.
1: pass - `make test` passed (1653 tests); applying the test to the merge base and running `python -m pytest tests/test_planning.py::test_button_reply -q` failed with `ImportError: cannot import name 'button_reply'`. `make check` passed.

## Summary

Planning actions now use per-card fetch feedback and plain-text replies; the server handles requests in threads. make check and make test pass. Browser behavior remains for the trial ticket to verify.

## History

- 2026-12-05T08:47:56Z witty-silver-jay → planning
- 2026-12-05T08:48:50Z witty-silver-jay planning → cold-read
- 2026-12-05T08:52:44Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:52:44Z witty-silver-jay cold-read → planning
- 2026-12-05T08:53:22Z witty-silver-jay planning → cold-read
- 2026-12-05T08:54:34Z witty-silver-jay: changed description
- 2026-12-05T08:56:16Z witty-silver-jay cold-read → planning
- 2026-12-05T08:56:19Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-NDMNTJ
- 2026-12-05T09:58:36Z witty-silver-jay: changed priority
- 2026-12-05T11:07:13Z brisk-pearl-dormouse todo → doing
- 2026-12-05T11:09:18Z brisk-pearl-dormouse: wrote the plan
- 2026-12-05T11:09:29Z brisk-pearl-dormouse: changed notes
- 2026-12-05T11:14:11Z brisk-pearl-dormouse: changed notes, summary
- 2026-12-05T11:16:01Z brisk-pearl-dormouse: changed owner
- 2026-12-05T11:16:01Z brisk-pearl-dormouse doing → review
- 2026-12-05T11:21:28Z eager-lilac-newt: changed notes; ticked acceptance criteria
- 2026-12-05T11:21:28Z eager-lilac-newt review → done
