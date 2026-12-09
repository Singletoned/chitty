---
title: 'Worktree writes: lock per worktree'
status: todo
created: 2026-12-09
moved_from: TASK-T5RC4G
---

## Description

Two Chitty writes at once in the same linked worktree can corrupt each other. On 2026-12-08 a planner ran two `chitty cold-read` commands together in one plan worktree, one per ticket. One failed with Git's `index.lock: File exists`. The planner was left with a commit holding a ticket at `status: cold-read` and a staged change setting it back to `planning`.

Cause: `Repo.write_lock()` in `src/chitty/store.py` locks only the main checkout; writes in linked worktrees take no lock. So two writes there race on Git's index. When a write fails, `Repo._all_or_nothing()` restores every ticket file and the index from its own snapshot, which can undo the other process's write.

Change: in a linked worktree, `Repo.write_lock()` takes an exclusive per-worktree lock: a `flock` on a file in that worktree's own Git directory (`git rev-parse --git-dir`), re-entrant in the same thread like `locks.main_checkout_lock`. Put the helper in `src/chitty/locks.py`. Writes in a linked worktree must still not wait for the main-checkout lock.

Out of scope: locking whole commands such as `cold-read` (each write is enough), the main-checkout lock, and the rebase and index changes `chitty land` makes in a worktree outside `Repo.write_lock()`. Landing holds the main-checkout lock and then writes in the worktree; no path takes the two locks in the opposite order, and it must stay that way.

Regression tests: `tests/test_main_checkout_lock.py` (including `test_ticket_worktree_write_does_not_wait`), `tests/test_cold_read_command.py`.

## Acceptance Criteria

- [ ] `tests/test_main_checkout_lock.py::test_linked_worktree_write_waits_for_its_lock`: while another process holds a linked worktree's write lock, `chitty edit TASK-1 --note first` run in that worktree makes no commit. After the lock is released, it and a following `chitty edit TASK-2 --note second` both exit 0, and each edit's commit holds its own note.
- [ ] `tests/test_main_checkout_lock.py::test_worktree_locks_are_independent`: two threads in one process each hold a different linked worktree's write lock at the same time (neither waits for the other).
- [ ] `tests/test_main_checkout_lock.py::test_worktree_lock_nested_entry`: entering a linked worktree's write lock again inside itself in one process does not deadlock, while another thread in the same process and another process both wait for the lock until the outer entry exits (as `test_different_threads_are_serialized` checks for the main checkout).

## History

- 2026-12-09T21:08:18Z quick-white-gannet → backlog
- 2026-12-09T21:08:19Z quick-white-gannet: changed notes
- 2026-12-09T21:18:38Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-T5RC4G
- 2026-12-09T21:26:56Z quick-white-gannet to-plan → planning
- 2026-12-09T21:27:36Z quick-white-gannet: changed title, description, acceptance criteria
- 2026-12-09T21:27:39Z quick-white-gannet planning → cold-read
- 2026-12-09T21:28:05Z quick-white-gannet: cold read
- 2026-12-09T21:28:07Z quick-white-gannet cold-read → planning
- 2026-12-09T21:28:19Z quick-white-gannet: changed description, acceptance criteria
- 2026-12-09T21:28:22Z quick-white-gannet planning → cold-read
- 2026-12-09T21:28:42Z quick-white-gannet: cold read
- 2026-12-09T21:28:45Z quick-white-gannet cold-read → planning
- 2026-12-09T21:28:53Z quick-white-gannet: changed description, acceptance criteria
- 2026-12-09T21:28:59Z quick-white-gannet planning → cold-read
- 2026-12-09T21:29:27Z quick-white-gannet: cold read
- 2026-12-09T21:29:35Z quick-white-gannet cold-read → planning
- 2026-12-09T21:29:44Z quick-white-gannet: replaced notes; changed description, acceptance criteria
- 2026-12-09T21:29:44Z quick-white-gannet planning → todo
