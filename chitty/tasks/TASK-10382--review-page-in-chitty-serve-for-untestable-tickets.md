---
title: Review page in `chitty serve` for untestable tickets
status: todo
labels:
  - epic:empty-queue
depends_on:
  - TASK-10376
created: 2026-12-06
moved_from: TASK-ZZVAD8
---

## Description

With `untestable_agent` set (TASK-10376), the runner works `untestable` tickets unseen and they end in `review`. Selection already skips them there (owner `untestable`) and `chitty list --needs-human` lists them, so they wait for the person. The person needs a quick way to check each one: scan the change, then approve, ask for changes, or talk to the worker.

Add a page at `/review` to `chitty serve` (`src/chitty/page.py`), linked from the header next to `Planning`. It lists every active ticket in `review` whose selection owner (`selection_owner` in `src/chitty/selection.py`) is `untestable`, oldest first. Each card shows the title, description, criteria, the latest notes, and the diff of the ticket branch against `main` (`git diff main...<branch>`, in a collapsible `<pre>`). If the branch does not exist, the card says `No branch <name>` instead of a diff. Each card has:

- **Approve:** sets the ticket `done` with the note `Reviewed: approved by the person on the review page.` Edit as the person (`human=True`, as `page_edit` in `page.py` does), so review independence holds; pass the existing internal `skip_verdicts=True` (`Edit` in `src/chitty/store.py`) because untestable criteria are optional. The page does not land: `chitty run` already lands `done` ticket branches before new work (`_land_pending` in `src/chitty/run.py`), so a slow landing check never blocks the page.
- **Suggest changes:** a textarea; sets the ticket `doing` with the note `Review failed (person): <text>`. The runner then works it again with the untestable agent.
- **Resume:** the copyable `chitty join <ID>` command, styled like the planning page's resume footer (`_render_resume_footer`).

Put the edits in `store.py` functions that the page calls, as the planning page's approve does, so `page.py` stays thin. Keep rendering in pure functions. Update `docs/plan/pipeline-and-feedback.md`: untestable tickets are worked by `untestable_agent` and reviewed by the person on this page.

Out of scope: making `chitty join` work for these tickets (a separate ticket); review of tickets that are not `untestable`.

## Acceptance Criteria

- [ ] A new test `tests/test_review_page.py::test_review_page_lists_untestable_review_tickets` creates a real ticket branch with one changed file, and checks that `GET /review` lists the `untestable` ticket in `review` with its title and the changed file in the diff, and does not list an unowned `review` ticket or an `untestable` ticket in `todo`. Start the server as `tests/test_planning.py` does.
- [ ] A new test `tests/test_review_page.py::test_approve_sets_done` checks that `POST /review/<ID>/approve` leaves the ticket `done` with a note starting `Reviewed:`, its owner still `untestable`, and redirects back to `/review`.
- [ ] A new test `tests/test_review_page.py::test_suggest_changes_returns_to_doing` checks that `POST /review/<ID>/changes` with feedback text leaves the ticket `doing` with a note starting `Review failed (person):` that contains the text, and that empty feedback is refused with status 400.

## History

- 2026-12-06T12:10:46Z calm-indigo-vole → planning
- 2026-12-06T12:11:02Z calm-indigo-vole: changed dependencies
- 2026-12-06T12:11:26Z calm-indigo-vole planning → cold-read
- 2026-12-06T12:12:09Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T12:12:09Z calm-indigo-vole cold-read → planning
- 2026-12-06T12:12:29Z calm-indigo-vole planning → todo
- 2026-12-06T12:12:35Z calm-indigo-vole: renumbered from TASK-ZZVAD8
