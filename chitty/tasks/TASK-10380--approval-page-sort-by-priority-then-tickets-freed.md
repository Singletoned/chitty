---
title: 'Approval page: sort by priority, then tickets freed'
status: todo
labels:
  - epic:empty-queue
created: 2026-12-06
moved_from: TASK-Z8H9Z8
---

## Description

The approval page (`chitty serve`, `src/chitty/page.py`) sorts waiting cards by outcome, then ID string (`render_page`). The person cannot see which approval frees the most work: on 2026-12-06, 13 tickets waited in `to-approve`, and approving TASK-10372 alone would have freed 6.

Sort the cards by:

1. effective priority, ascending (lower rank is more urgent): `effective_rank` in `src/chitty/selection.py`, which also counts the priorities of the tickets a ticket holds up, using `repo.config.priority_names`;
2. then the number of tickets it holds up (`held_up` in `selection.py`), most first;
3. then `TaskId` order (so `TASK-9` before `TASK-10`).

This replaces the outcome sort. Invalid-record cards stay first.

Facts must come from every active ticket, not only the waiting ones `do_GET` loads now. `_selection_facts` is private to `src/chitty/store.py`: move the fact-building out of `blocker_rows` into a public `Repo` method that returns the facts, and use it from both `blocker_rows` and `do_GET`. `do_GET` computes, per waiting ticket ID, its sort key and held-up count and passes them to `render_page` as a new required parameter `ranks: dict[str, tuple[int, int, bool]]` (ID → effective rank, held-up count, has open questions), so `render_page` stays pure. A waiting ID missing from `ranks` raises `KeyError`. Update the existing `render_page` calls in `tests/test_planning.py` to pass `ranks`. "Has open questions" is `bool(task.open_questions)` (unchecked and unanswered, `model.py`), computed in `do_GET`; the `tickets` dicts do not carry it.

On each card's title line, show the glyphs `chitty list` shows: the status glyph (`STATUS_GLYPHS` in `src/chitty/model.py`) and `label_summary(labels, open_questions=...)`, passing the open-questions flag from `ranks`; and `🚧N` (`BLOCKER_GLYPH` and the held-up count) whenever N > 0. The page shows the count even for a ticket that itself waits on another, unlike `chitty list`'s chain-end marker: here it answers "how much does approving this free?".

Out of scope: page filters; `chitty list`.

## Acceptance Criteria

- [ ] A new Hypothesis test `tests/test_planning.py::test_render_page_orders_cards_by_rank` gives `render_page` waiting records and random `ranks`, in shuffled input order, and checks the `<article id="...">` cards (invalid cards excluded) appear sorted by rank ascending, then held-up count descending, then `TaskId` ascending.
- [ ] A new Hypothesis test `tests/test_planning.py::test_card_shows_glyphs` varies the held-up count from 0 to 10 and checks the card shows the status glyph, the `bug` label as `🐞`, and `🚧N` exactly when N > 0.
- [ ] Regression tests: `tests/test_list_blockers.py` passes unchanged after `blocker_rows` uses the new `Repo` method.

## History

- 2026-12-06T11:30:23Z calm-indigo-vole → planning
- 2026-12-06T11:31:49Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:33:42Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:33:42Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:34:02Z calm-indigo-vole: changed acceptance criteria
- 2026-12-06T11:35:05Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:36:23Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:36:23Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:36:47Z calm-indigo-vole planning → todo
- 2026-12-06T11:37:16Z calm-indigo-vole: renumbered from TASK-Z8H9Z8
