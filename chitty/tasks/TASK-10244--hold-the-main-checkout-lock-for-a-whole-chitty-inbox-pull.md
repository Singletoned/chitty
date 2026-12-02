---
title: Hold the main checkout lock for a whole `chitty inbox --pull`
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Found while planning `TASK-419` (superseded by `TASK-428`, which added `locks.main_checkout_lock`).

`TASK-428` holds the lock inside `Repo._all_or_nothing`, so a single write is covered. Two batched writes still leave the main checkout dirty without the lock held. `inbox.pull` (`src/chitty/inbox.py` around line 145) turns `autocommit` off, calls `repo.add` and `repo.edit` once per suggestion (each takes and releases the lock), then calls `repo.finalize(..., "pull")` to commit. `import_backlog` (`src/chitty/import_backlog.py` around line 317) does the same before `repo.finalize(..., "import")`. `Repo.finalize` and `_commit` take no lock. So a landing's `git.require_clean(main_root)` in `_land_locked` (`src/chitty/run.py`) can run between the adds and the commit and fail with `working tree is dirty`. The runner then records `error` on a ticket whose review passed. This is the same failure `TASK-419` described, and planners run `chitty inbox --pull` in the main checkout often.

Likely fix: hold `locks.main_checkout_lock(repo.root)` from the first add through `finalize` in both functions, when the root is the main checkout and not a linked worktree. `main_checkout_lock` is now re-entrant within a process (see its docstring), so the nested `_all_or_nothing` calls will not deadlock. A test like `tests/test_main_checkout_lock.py::test_a_write_in_the_main_checkout_waits_for_the_lock` could check that a holder process makes `inbox --pull` wait. Alternatively, `finalize` could own the lock with a batch context manager on `Repo`.

## Notes

### 2026-12-02T15:48:32Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:31Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:32Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:51Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:44Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:12:11Z plan-loop: changed owner
- 2026-12-02T20:12:11Z plan-loop to-plan → planning
