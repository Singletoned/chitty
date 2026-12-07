---
title: 'Owner-clearing property tests: model every rule'
status: todo
created: 2026-12-07
moved_from: TASK-XGNZGQ
---

## Description

`make thorough` (2026-12-06 and again 2026-12-07) fails two property tests in `tests/test_check_edit.py`, because each models only some of the owner-clearing rules in `check_edit` (`src/chitty/store.py`, the `replace(edit, owner="")` returns at its end). `check_edit` clears the owner (`owner=""`) when the edit sets no owner and:

1. the ticket was `blocked`, owned by `human`, and moves to a status in `UNBLOCK_CLEAR_OWNER_STATUSES`;
2. it enters `review` from any other status;
3. it returns from `doing` or `review` to `to-plan` (`returning_to_planning`), unless that return is escalated after `PLANNING_RETURN_LIMIT` returns.

Failing examples: `test_unblocking_clears_human_owner(previous_status='backlog', new_status='review', current_owner=None, edit_owner=None)` misses rule 2; `test_entering_review_clears_owner(previous_status='doing', new_status='to-plan', current_owner=None, edit_owner=None)` misses rule 3. The code is right; the tests are wrong.

Add one helper in `tests/test_check_edit.py` that returns the expected owner from the three rules, and use it in both tests. `make_task` builds tickets with no prior returns, so rule 3 never escalates there; the helper covers only that no-history case.

## Acceptance Criteria

- [ ] Add the two failing examples above as `@example`s to their tests, and make both tests use the shared helper; `TEST_TIER=thorough .venv/bin/pytest tests/test_check_edit.py` passes. With only the `@example`s added, both tests fail today.

## History

- 2026-12-07T21:40:21Z kind-ochre-toad → backlog
- 2026-12-07T21:40:22Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-XGNZGQ
- 2026-12-07T22:20:33Z kind-ochre-toad: changed notes
- 2026-12-07T22:37:12Z kind-ochre-toad backlog → planning
- 2026-12-07T22:37:14Z kind-ochre-toad: replaced notes; changed title, description, acceptance criteria
- 2026-12-07T22:37:17Z kind-ochre-toad planning → todo
- 2026-12-07T22:37:41Z kind-ochre-toad todo → planning
- 2026-12-07T22:37:43Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:39:51Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:39:55Z kind-ochre-toad: changed description
- 2026-12-07T22:39:55Z kind-ochre-toad planning → todo
