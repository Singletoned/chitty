---
title: '`untestable` label: stop holding tickets'
status: todo
labels:
  - epic:owner-labels
  - needs-minor
depends_on:
  - TASK-10387
created: 2026-12-07
moved_from: TASK-NFWYSC
---

## Description

An unowned ticket labelled `untestable` counts as owned by `untestable`, so the runner never reviews it (`selection_owner` in `src/chitty/selection.py:69`). After this ticket, labels only describe tickets, and only the owner holds a ticket. A worker who cannot show with a test or check that the change is right hands the review to a person by moving the ticket to `review` with `--owner human`. `check_edit` already keeps an owner given in the same edit (`store.py:2363`).

- `src/chitty/selection.py`: remove `selection_owner` and `UNTESTABLE_OWNER`. Callers (`selection.py` lines 174, 237, 244, 247, 252, 359; `store.py` lines 84, 477, 506) use `fact.owner`. `needs_human` (line 82) lists owner `human` only. The `untestable` checks in `run.py:306` and `planning.py:215` are removed by `TASK-10387`.
- `/review` page in `chitty serve` (`Repo.review_tickets` and `Repo.review_page_edit` in `src/chitty/store.py` near line 472): list and act on `review` tickets whose owner is `human` (`fact.owner == "human"` at lines 477 and 506). Approve sets `done` and clears the owner. "Suggest changes" sets `doing` and clears the owner (`owner=""` in its `Edit`, near line 515); otherwise the ticket stays owned by `human` and the runner refuses it. Update the `owner="untestable"` fixture and assertions in `tests/test_review_page.py`.
- `page_edit` in `src/chitty/page.py:604`: approving a planned ticket on the planning page passes `owner=None`, which leaves the owner as it is: a planner may have named an agent or `human`.
- Guides, which reach every repository: in `src/chitty/roles/work.md` near line 34, add one sentence: if no test or check can show the change is right, move to review with `--owner human` so a person reviews it. In `src/chitty/roles/plan.md` lines 9-10, remove "Set its owner to `untestable` too" (saves about the same words). Update the `untestable` bullet in `docs/plan/pipeline-and-feedback.md`.

Out of scope: the `human` context, and the other `untestable` rules: skipping the cold read, and a person closing an `untestable` ticket directly (`direct_done_refusal`, `store.py:1490`). Existing tickets owned `untestable` are left as they are; the person decides about them after this lands.

Regression tests: `make test` passes once tests that rely on the label holding a ticket, and `tests/test_review_page.py`, are updated.

## Acceptance Criteria

- [ ] `tests/test_next.py::test_untestable_label_does_not_hold_review`: `chitty next` selects an unowned `review` ticket labelled `untestable` (fails on current code).
- [ ] `tests/test_review_page.py::test_review_page_lists_human_owned_review`: `GET /review` lists a `review` ticket owned by `human` (set with `chitty edit -s review --owner human`) and not an unowned `review` ticket labelled `untestable`.
- [ ] `tests/test_review_page.py::test_suggest_changes_clears_owner`: `POST /review/<ID>/changes` on a `review` ticket owned by `human` leaves it `doing` with no owner.

## History

- 2026-12-07T17:33:29Z plucky-ebony-falcon → planning
- 2026-12-07T17:33:58Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T17:36:14Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:11:37Z plucky-ebony-falcon: changed description
- 2026-12-07T21:11:39Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:11:46Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:14:18Z plucky-ebony-falcon: changed description
- 2026-12-07T21:14:18Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:14:20Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:14:31Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:14:53Z plucky-ebony-falcon: renumbered from TASK-NFWYSC
