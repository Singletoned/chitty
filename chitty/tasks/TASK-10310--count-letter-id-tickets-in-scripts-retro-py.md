---
title: Count letter-ID tickets in `scripts/retro.py`
status: todo
labels:
  - bug
created: 2026-12-03
moved_from: TASK-H6JTJY
---

## Description

The person decided on 2026-12-04 to keep `scripts/retro.py`: retros still use it.

It skips every ticket whose ID has a letter in it, such as `TASK-GHY5GT` (four such tickets are in `chitty/tasks/` now). `TICKET_GLOB` in `scripts/retro.py` is `chitty/**/[A-Z]*-[0-9]*--*.md`, which needs a digit straight after the dash. IDs may also be letters and digits (`ID_RE` in `src/chitty/ids.py`). Change the glob so these tickets count too, for example `chitty/**/[A-Z]*-[A-Z0-9]*--*.md`. Keep the script standard library only.

Add `tests/test_retro.py::test_letter_id_ticket_is_read`: like `test_ticket_without_created_date_fails_loudly`, but the broken ticket is `TASK-AB12CD--broken.md`, and the script must fail naming `TASK-AB12CD`. Today the script skips the file and succeeds, so the test fails.

No property test: there are two ID forms, and the existing and new tests cover both.

Out of scope: where the script lives (`TASK-10287`), and any other change to its figures.

## Acceptance Criteria

- [ ] `tests/test_retro.py::test_letter_id_ticket_is_read` passes, and fails with the old `TICKET_GLOB`.
- [ ] Regression tests: `.venv/bin/pytest tests/test_retro.py` passes, and so does `make check`.

## Questions

- [x] Do retros still use `scripts/retro.py`: keep it, or delete it with its tests?

  Keep it (the person, 2026-12-04).

## History

- 2026-12-03T20:30:32Z plan-loop → planning
- 2026-12-03T20:30:37Z plan-loop: changed questions
- 2026-12-03T21:23:40Z plan-loop: renumbered from TASK-H6JTJY
- 2026-12-04T12:03:52Z plan-loop: changed title, labels, description, acceptance criteria, questions
- 2026-12-04T12:03:52Z plan-loop planning → cold-read
- 2026-12-04T12:04:56Z plan-loop cold-read → to-approve
- 2026-12-04T19:56:04Z human: changed owner
- 2026-12-04T19:56:04Z human to-approve → todo
