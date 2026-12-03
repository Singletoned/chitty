---
title: Clear the human owner when a blocked ticket returns to review
status: todo
labels:
  - bug
created: 2026-12-02
---

## Description

When a ticket leaves `blocked` with owner `human`, `check_edit` in
`src/chitty/store.py` clears the owner unless the same edit passes `--owner`.
It does this only for statuses in `UNBLOCK_CLEAR_OWNER_STATUSES`, which omits
`review`. So `chitty edit <ID> -s review` on a blocked ticket keeps owner
`human`, and `chitty run` skips the ticket until someone clears the owner.

Add `review` to `UNBLOCK_CLEAR_OWNER_STATUSES`. Both front ends reach it
through `Repo.edit`, so nothing else in `src/` changes.

Change `test_unblocking_clears_human_owner` in `tests/test_check_edit.py`: add
`review` to its expected statuses, keeping them as a literal set rather than
the constant, and add
`@example("blocked", "review", "human", None)` so every run tries this case.

Out of scope:

- `blocked` → `error`, `done` or `dropped`, which keep the owner as now.
- Owners other than `human`.
- Remembering whether the block or an earlier edit set the owner.
- Editing a branch ticket from the main checkout: `chitty edit --human`
  already does this for a person.

## Acceptance Criteria

- [ ] `tests/test_check_edit.py::test_unblocking_clears_human_owner` checks that moving a `human`-owned ticket from `blocked` to `review` clears the owner when the edit passes no `--owner`. It fails without the change to `src/chitty/store.py`.

## History

- 2026-12-02T15:48:22Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:23Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:01Z kind-ebony-gannet: changed summary
- 2026-12-02T15:50:01Z kind-ebony-gannet backlog → dropped
- 2026-12-03T19:42:29Z kind-ebony-gannet: changed labels, notes, summary
- 2026-12-03T19:42:29Z kind-ebony-gannet dropped → to-plan
- 2026-12-03T20:02:17Z plan-loop: changed owner
- 2026-12-03T20:02:17Z plan-loop to-plan → planning
- 2026-12-03T20:02:59Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-03T20:02:59Z plan-loop planning → cold-read
- 2026-12-03T20:04:18Z plan-loop: changed acceptance criteria
- 2026-12-03T20:04:45Z plan-loop cold-read → to-approve
- 2026-12-03T22:45:21Z human: changed owner
- 2026-12-03T22:45:21Z human to-approve → todo
