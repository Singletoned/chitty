---
title: '`human` context: stop holding tickets'
status: todo
labels:
  - epic:TASK-262
  - epic:owner-labels
  - needs-minor
created: 2026-12-07
moved_from: TASK-C586RG
---

## Description

Contexts are being removed (`TASK-262`). A ticket should wait on the person only when its owner is `human`. But selection still skips any ticket in the context named `human` (`chitty/human/`), so there are two ways to hold a ticket for a person. Remove the context check.

- `src/chitty/selection.py`: drop the `context == "human"` checks in `needs_human` (line 82; drop its `context` parameter), `skip_reason` (line 170) and `empty_queue_summary` (line 232). Update the caller in `src/chitty/cli.py` near line 784 and the direct calls in `tests/test_list_needs_human.py`.
- `src/chitty/store.py`: drop the `stored.context != "human"` check in `_skip_reason` (near line 3274) and the "cannot run human ticket" refusal in `_ticket_action` (near line 3307). The `owner == "human"` checks stay.
- Migration: in `check.fix` (`src/chitty/check.py:184`), set owner `human` on every active, unowned ticket in the `human` context. Skip archived tickets (the loop visits both). Do the check and write outside the per-file `try ... except ChittyError: continue`, so a failed write is not swallowed. Identify the context by its name, `human`. The migration only happens when someone runs `chitty fix`; the `needs-minor` release notes must say to run it. Run it on this repository in the same commit (today its only active `human` ticket, `HUMAN-16`, already has owner `human`).
- Update tests that expect a ticket in the `human` context to be skipped (for example in `tests/test_next.py`, `tests/test_cli.py`, `tests/test_check.py`, `tests/test_autocommit.py`, `tests/config_strategies.py`): give those tickets owner `human` instead.

Out of scope: storing the owner as a label (`epic:owner-labels`), the `[contexts]` config, and the directories themselves. `chitty add` can no longer target a context (`TASK-10182`), so new tickets cannot land in `human`.

## Acceptance Criteria

- [ ] `tests/test_next.py::test_human_directory_does_not_hold`: `chitty next` selects an unowned `todo` ticket in the `human` context (fails on current code).
- [ ] `tests/test_fix_human_owner.py::test_fix_sets_human_owner`: `chitty fix` gives owner `human` to an active unowned ticket in the `human` context, and changes neither an archived one nor one owned by someone else.
- [ ] Regression test: `chitty run --ticket` on a ticket owned by `human` is still refused with "owner is human".

## History

- 2026-12-07T17:33:46Z plucky-ebony-falcon → planning
- 2026-12-07T17:34:01Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T17:36:01Z plucky-ebony-falcon: changed description
- 2026-12-07T17:36:01Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T17:36:03Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:11:48Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:14:22Z plucky-ebony-falcon: changed description
- 2026-12-07T21:14:22Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:14:24Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:14:33Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:14:53Z plucky-ebony-falcon: renumbered from TASK-C586RG
