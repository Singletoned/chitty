---
title: 'Owner-clearing property tests: model every rule'
status: done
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

- [x] Add the two failing examples above as `@example`s to their tests, and make both tests use the shared helper; `TEST_TIER=thorough .venv/bin/pytest tests/test_check_edit.py` passes. With only the `@example`s added, both tests fail today.

## Plan

Add the reported examples and confirm both fail, then share a no-history owner-clearing model across the properties and run thorough tests and checks.

## Notes

### 2026-12-08T02:38:55Z eager-ginger-ibis

Decided: planning returns with an explicit owner -> model the unconditional clear, because check_edit clears it regardless of edit.owner; the thorough property found doing to to-plan with owner agent. The two requested examples both failed before the shared model.

### 2026-12-08T02:45:21Z zesty-umber-gannet

Reviewed: Shared model matches the no-history rules.
1: pass - `TEST_TIER=thorough .venv/bin/pytest tests/test_check_edit.py` (16 passed) and `make check` pass. On the merge base with only the two requested examples added, `pytest -q tests/test_check_edit.py -k 'unblocking_clears_human_owner or entering_review_clears_owner'` failed both with `'' == None`. In a detached worktree, disabling the review clear and then the planning-return clear made the corresponding updated property fail (`None == ''`).

## Summary

Shared the no-history owner-clearing model between both properties and added the reported examples plus an explicit-owner planning return. Both reported examples failed before the fix; thorough test_check_edit and make check pass.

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
- 2026-12-08T02:35:53Z eager-ginger-ibis todo → doing
- 2026-12-08T02:38:06Z eager-ginger-ibis: wrote the plan
- 2026-12-08T02:38:55Z eager-ginger-ibis: changed notes
- 2026-12-08T02:39:17Z eager-ginger-ibis: changed summary
- 2026-12-08T02:41:08Z eager-ginger-ibis: changed owner
- 2026-12-08T02:41:08Z eager-ginger-ibis doing → review
- 2026-12-08T02:45:21Z zesty-umber-gannet: changed notes; ticked acceptance criteria
- 2026-12-08T02:45:21Z zesty-umber-gannet review → done
