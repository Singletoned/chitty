---
title: "Land: accept any prefix's ticket branch, e.g. `circuit-1`"
status: todo
created: 2026-12-09
moved_from: TASK-CG8C53
---

## Description

Chitty names a ticket branch after the ticket ID in lower case (`str(action.id).lower()` in `src/chitty/run.py`), so a project with prefix `CIRCUIT` gets branches like `circuit-113`. But `land()` in `src/chitty/land.py` and `land_branch()` in `src/chitty/run.py` treat a branch as a ticket branch only if it starts with `task-`. In any project whose prefix is not `TASK`, `chitty land` in a ticket worktree fails with `landing requires a plan/ or task- branch`. Seen in circuitry on 2026-12-09: reviewers had to fast-forward `main` by hand.

Change:

- Add a pure function `ticket_branch_id(prefixes, branch)` to `src/chitty/land.py`. It returns the `TaskId` when `ids.ID_RE` fully matches `branch`, its prefix is in `prefixes`, and `branch == str(task_id).lower()`. Otherwise it returns `None`. Only lower-case names count, because that is how Chitty names ticket branches and how `_land_locked()` finds them again.
- Call it from `land()` and `land_branch()` in place of `startswith("task-")`, passing the prefixes of `repo.contexts()` (as `_remove_merged_branches` in `src/chitty/run.py` already collects them).
- Change the refusal to `landing requires a plan/ or ticket branch`.
- Tests need a landing repository with another prefix: give `make_landing()` in `tests/conftest.py` the prefix, and derive its ticket and branch names (and `finish_ticket()`'s filename) from it.

Out of scope: changing how branches are named, and `_remove_merged_branches`.

Regression tests: `tests/test_land.py`, `tests/test_landing.py`.

## Acceptance Criteria

- [ ] Property test `tests/test_land.py::test_ticket_branch_id` (Hypothesis): with varying prefix sets and IDs, `ticket_branch_id` returns the ID for `str(task_id).lower()` when the ID's prefix is in the set, and `None` for any other case of that name, for a prefix not in the set, for `plan/` names, and for names `ids.ID_RE` does not fully match.
- [ ] `tests/test_land.py::test_land_ticket_branch_other_prefix`: in a landing repository with prefix `CIRCUIT`, `chitty land` on branch `circuit-1` after `chitty edit CIRCUIT-1 -s to-plan --note "..."` lands that edit as one commit on `main`. It fails today with `landing requires a plan/ or task- branch`.
- [ ] `tests/test_land.py::test_land_done_ticket_branch_other_prefix`: in the same kind of repository, `chitty land` on `circuit-1` with a code change and the ticket `done` puts the code change on `main`, as `test_land_done_task_branch_with_code_change` does for `task-1`. It fails today.

## History

- 2026-12-09T21:08:17Z quick-white-gannet → backlog
- 2026-12-09T21:08:17Z quick-white-gannet: changed notes
- 2026-12-09T21:18:29Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-CG8C53
- 2026-12-09T21:21:13Z quick-white-gannet to-plan → planning
- 2026-12-09T21:21:31Z quick-white-gannet: changed title, description, acceptance criteria
- 2026-12-09T21:21:39Z quick-white-gannet planning → cold-read
- 2026-12-09T21:22:02Z quick-white-gannet: cold read
- 2026-12-09T21:22:04Z quick-white-gannet cold-read → planning
- 2026-12-09T21:22:18Z quick-white-gannet: changed description, acceptance criteria
- 2026-12-09T21:22:20Z quick-white-gannet planning → cold-read
- 2026-12-09T21:22:46Z quick-white-gannet: cold read
- 2026-12-09T21:22:48Z quick-white-gannet cold-read → planning
- 2026-12-09T21:22:54Z quick-white-gannet: replaced notes
- 2026-12-09T21:22:54Z quick-white-gannet planning → todo
