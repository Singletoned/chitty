---
title: '`untestable` label: stop holding tickets'
status: todo
labels:
  - epic:owner-labels
  - needs-minor
depends_on:
  - TASK-10387
  - TASK-10435
  - TASK-10437
created: 2026-12-07
moved_from: TASK-NFWYSC
---

## Description

An unowned ticket labelled `untestable` counts as owned by `untestable`, so the runner never reviews it (`selection_owner` in `src/chitty/selection.py:69`). After this ticket, labels only describe tickets, and only the owner holds a ticket. Who works and reviews an `untestable` ticket comes from config: `[label_owners]` (`TASK-10437`) sets the owner when the ticket enters its `work` or `review` step. This ticket waits until this repository has that config (`TASK-10435`), so `untestable` reviews keep going to the person.

- `src/chitty/selection.py`: remove `selection_owner` and `UNTESTABLE_OWNER`. Callers (`selection.py` lines 174, 237, 244, 247, 252, 359; `store.py` lines 84, 477, 506) use `fact.owner`. `needs_human` (line 82) lists owner `human` only. The `untestable` checks in `run.py:306` and `planning.py:215` are removed by `TASK-10387`.
- `/review` page in `chitty serve` (`Repo.review_tickets` and `Repo.review_page_edit` in `src/chitty/store.py` near line 472): list and act on `review` tickets whose owner is `human` (`fact.owner == "human"` at lines 477 and 506). Approve sets `done` and clears the owner. "Suggest changes" (near line 515) sets `doing` with an explicit owner: `label_owner(labels, "doing", label_owners)` (the `work` owner) (`TASK-10437`), or `""` when that is `None`. It must not stay owned by `human`, or the runner refuses it. Update the `owner="untestable"` fixture and assertions in `tests/test_review_page.py`.
- `page_edit` in `src/chitty/page.py:604`: approving a planned ticket on the planning page today passes `owner="untestable"` or `""`. Change it to `owner=None`, so the owner the planner set (an agent or `human`) is kept.
- Update the `untestable` bullet in `docs/plan/pipeline-and-feedback.md`.

No guide text changes. Out of scope: the `human` context; the plan guide (`TASK-10434`); direct `done` (`TASK-10436`).

Regression tests: `make test` passes once `tests/test_next.py::test_untestable_label_without_owner_is_not_selected` (line 487) is replaced by criterion 1 and `tests/test_review_page.py` is updated.

## Acceptance Criteria

- [ ] `tests/test_next.py::test_untestable_label_does_not_hold_review`: `chitty next` selects an unowned `review` ticket labelled `untestable` (fails on current code).
- [ ] `tests/test_review_page.py::test_review_page_lists_human_owned_review`: `GET /review` lists a `review` ticket owned by `human` (set with `chitty edit -s review --owner human`) and not an unowned `review` ticket labelled `untestable`.
- [ ] `tests/test_review_page.py::test_suggest_changes_clears_owner`: `POST /review/<ID>/changes` on a `review` ticket owned by `human` leaves it `doing` with no owner when no `[label_owners]` entry applies, and with owner `writer` when `writer` is in `[agent_commands]` and `[label_owners.untestable] work = "writer"` is set.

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
- 2026-12-07T21:39:08Z plucky-ebony-falcon: changed dependencies, description
- 2026-12-07T21:39:08Z plucky-ebony-falcon todo → planning
- 2026-12-07T21:39:11Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:39:15Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:40:48Z plucky-ebony-falcon: changed dependencies, description
- 2026-12-07T21:40:48Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:40:51Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:40:59Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:55:19Z plucky-ebony-falcon: changed description
- 2026-12-07T21:55:21Z plucky-ebony-falcon: changed acceptance criteria
