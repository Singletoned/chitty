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

Contexts are being removed (`TASK-262`). A ticket should wait on the person only when its owner is `human`. But the selection rules still treat any ticket in the context named `human` (`chitty/human/`) as waiting on the person, so there are two ways to hold a ticket. Remove the context check.

- `src/chitty/selection.py`: drop the `context == "human"` checks in `needs_human` (line 82; drop its `context` parameter, so it takes `status` and `owner`), `skip_reason` (line 170) and `empty_queue_summary` (line 232). Update the caller in `src/chitty/cli.py` near line 784 and the direct calls in `tests/test_list_needs_human.py`.
- `src/chitty/store.py`: drop the `stored.context != "human"` check in `_skip_reason` (near line 3274) and the "cannot run human ticket" refusal in `_ticket_action` (near line 3307). The `owner == "human"` checks stay.
- Migration: in `check.fix` (`src/chitty/check.py:184`), set owner `human` on every active, unowned ticket in the `human` context. Put the check and write in the second loop, after the `source` and duplicate-ID skips and before the `try:` (the `depends_on` branch inside it ends with `continue`, so a write after it would be skipped). Skip archived tickets with the loop's `archived` flag. Keeping it outside the `try ... except ChittyError: continue` means a failed write is not swallowed. Identify the context by its name, `human`. The migration only happens when someone runs `chitty fix`; the `needs-minor` release notes must say to run it. Run it on this repository in the same commit (today its only active `human` ticket, `HUMAN-16`, already has owner `human`).
- Update tests that expect an unowned ticket in the `human` context to be held (for example `tests/test_next.py` near lines 426 and 471, `tests/test_cli.py`, `tests/test_check.py`, `tests/config_strategies.py`), and the oracles in `tests/test_property_next.py` that copy the `context == "human"` rule (near lines 105, 246 and 407): give those tickets owner `human` instead, and drop the context rule from the oracles.

`chitty next` and `chitty run` still never pick a ticket in `chitty/human/` or any other unconfigured directory: `next_queue` (`src/chitty/store.py`) skips every context not in `repo.config.contexts`, and only `tasks` is configured (Unconfigured directories, `TASK-10295`). This ticket does not change that.

Out of scope: selecting tickets from unconfigured directories, storing the owner as a label (`epic:owner-labels`), the `[contexts]` config, and the directories themselves. `chitty add` can no longer target a context (`TASK-10182`), so new tickets cannot land in `human`.

## Acceptance Criteria

- [ ] `tests/test_property_selection_context.py::test_selection_ignores_context`: a Hypothesis property over `TicketFacts` (vary status, owner, archived, locked and context, including `human`) that `selection.skip_reason` and `selection.empty_queue_summary` give the same result when only `context` changes; plus an example that `needs_human("todo", None)` is `False` (today `needs_human("todo", "human", None)` is `True`). Fails on current code.
- [ ] `tests/test_fix_human_owner.py::test_fix_sets_human_owner`: `chitty fix` gives owner `human` to an active unowned ticket in the `human` context, and changes neither an archived one nor one owned by someone else.
- [ ] Regression test: `chitty run --ticket` on a ticket owned by `human` is still refused with "owner is human".

## Plan

Add the failing property and migration tests, then remove the context-based holds and migrate active unowned `human`-context tickets in `fix`. Update existing expectations, run `chitty fix` on this repository, then `make format`, `make check` and `make test`.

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
- 2026-12-07T21:19:18Z witty-bronze-crane todo → doing
- 2026-12-07T21:21:34Z witty-bronze-crane: wrote the plan
- 2026-12-07T21:26:30Z witty-bronze-crane: changed owner, notes
- 2026-12-07T21:26:30Z witty-bronze-crane doing → to-plan
- 2026-12-07T21:27:01Z plan-loop: changed owner
- 2026-12-07T21:27:01Z plan-loop to-plan → planning
- 2026-12-07T21:28:10Z plan-loop: replaced notes; changed description, acceptance criteria; wrote the plan
- 2026-12-07T21:28:27Z plan-loop: changed acceptance criteria
- 2026-12-07T21:28:37Z plan-loop planning → cold-read
- 2026-12-07T21:29:49Z plan-loop: changed description, acceptance criteria
- 2026-12-07T21:29:57Z plan-loop: changed description
- 2026-12-07T21:29:57Z plan-loop cold-read → planning
- 2026-12-07T21:29:59Z plan-loop planning → to-approve
- 2026-12-09T08:09:50Z human: changed owner
- 2026-12-09T08:09:50Z human to-approve → todo
