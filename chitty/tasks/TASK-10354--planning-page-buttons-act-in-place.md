---
title: "Planning page: buttons act in place"
status: todo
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

- [ ] New test `tests/test_planning.py::test_button_reply`, a property test with Hypothesis over ticket IDs and non-empty error texts: for each action (`approve`, `drop`, `backlog`, `answers`, `discuss`) with no error, `button_reply` returns `200` and that action's line above, distinct per action, with the ticket ID only in the `discuss` line; with an error it returns `409` and the error text.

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
