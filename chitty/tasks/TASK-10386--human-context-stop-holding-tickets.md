---
title: '`human` context: stop holding tickets'
status: done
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

- [x] `tests/test_property_selection_context.py::test_selection_ignores_context`: a Hypothesis property over `TicketFacts` (vary status, owner, archived, locked and context, including `human`) that `selection.skip_reason` and `selection.empty_queue_summary` give the same result when only `context` changes; plus an example that `needs_human("todo", None)` is `False` (today `needs_human("todo", "human", None)` is `True`). Fails on current code.
- [x] `tests/test_fix_human_owner.py::test_fix_sets_human_owner`: `chitty fix` gives owner `human` to an active unowned ticket in the `human` context, and changes neither an archived one nor one owned by someone else.
- [x] Regression test: `chitty run --ticket` on a ticket owned by `human` is still refused with "owner is human".

## Plan

Add failing selection and migration tests, remove context-based holds, migrate active unowned human-context tickets in fix, update existing tests and run checks.

## Notes

### 2026-12-09T08:14:27Z lively-khaki-toad

The new selection property and migration test both fail on the original code: context changes the skip reason and fix leaves the owner unset.

### 2026-12-09T08:19:29Z lively-khaki-toad

Ran chitty fix in the ticket worktree; it skipped HUMAN-16 because its authoritative copy is on main. That copy already has owner human, so no repository migration was needed. Existing test_run_ticket exercises the owner-is-human refusal.

### 2026-12-09T08:36:45Z zesty-hazel-toad

Reviewed: Selection uses owner rather than context, and fix migrates unowned human-context tickets.
1: pass - Selection property and needs_human example pass in make test; on the merge base, pytest tests/test_property_selection_context.py failed with human-context skip mismatch and the old function signature.
2: pass - Migration test passes in make test; on the merge base, pytest tests/test_fix_human_owner.py failed because the active ticket owner remained None.
3: pass - Existing run --ticket human-owner refusal regression in tests/test_next.py passes in make test.
make check and make test passed (1830 tests, 759 subtests).

## Summary

Selection now holds tickets for a person by owner, not human context. Run chitty fix after upgrading to migrate active unowned tickets in the old human context. Verified make check and make test (1830 passed); selection and migration tests failed before the fix.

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
- 2026-12-09T08:10:48Z lively-khaki-toad todo → doing
- 2026-12-09T08:13:27Z lively-khaki-toad: ran work with agent_command
- 2026-12-09T08:13:42Z lively-khaki-toad: wrote the plan
- 2026-12-09T08:14:27Z lively-khaki-toad: changed notes
- 2026-12-09T08:19:29Z lively-khaki-toad: changed notes, summary
- 2026-12-09T08:30:41Z lively-khaki-toad: changed owner
- 2026-12-09T08:30:41Z lively-khaki-toad doing → review
- 2026-12-09T08:33:55Z zesty-hazel-toad: ran review with agent_command
- 2026-12-09T08:36:45Z zesty-hazel-toad: changed notes; ticked acceptance criteria
- 2026-12-09T08:36:45Z zesty-hazel-toad review → done
