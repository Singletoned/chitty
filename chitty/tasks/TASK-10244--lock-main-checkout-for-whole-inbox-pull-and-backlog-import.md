---
title: Lock main checkout for whole `inbox --pull` and backlog import
status: todo
labels:
  - bug
created: 2026-12-02
---

## Description

`chitty inbox --pull` and `chitty import backlog-md` leave the main checkout dirty without holding the main-checkout lock. A landing can then fail with `working tree is dirty` and record `error` on a ticket whose review passed. Planners run `chitty inbox --pull` in the main checkout often.

Why: `Repo._all_or_nothing` (`src/chitty/store.py`) takes `locks.main_checkout_lock` for one write only. `inbox.pull` (`src/chitty/inbox.py`) turns `autocommit` off, calls `repo.add` and `repo.edit` once per suggestion (each takes and releases the lock), then commits with `repo.finalize(..., "pull")`, which takes no lock. `import_directory` (`src/chitty/import_backlog.py`) writes task files directly and removes the sources with `git.remove_sources`, then calls `repo.finalize(..., "import")`. Meanwhile `_land_locked` in `src/chitty/run.py` takes the lock and runs `git.require_clean(main_root)`.

Fix:

- Add a `Repo.write_lock()` context manager in `store.py`: it holds `locks.main_checkout_lock(self.root)` when the root is a Git repository and not a linked worktree, and does nothing otherwise. This is the condition `_all_or_nothing` uses now; make `_all_or_nothing` use `write_lock()`.
- In `inbox.pull`, hold `repo.write_lock()` from before the first `repo.add` until after `repo.finalize`, including the rollback in the `except` branch. Claiming and releasing inbox files may stay outside it.
- In `import_directory`, hold `repo.write_lock()` from before its `prepare_write()` and `git.require_clean` calls until after `repo.finalize`, including the rollback, so two imports cannot both pass the clean check.

`main_checkout_lock` is re-entrant within a process, so the nested `_all_or_nothing` and `_prepare_write` entries do not deadlock.

Tests: add them to `TestMainCheckoutLock` in `tests/test_main_checkout_lock.py`. Its `setUp` makes a Git repository with `autocommit = true`, which the tests need: `git.commit` only runs with autocommit on.

- Check the lock from a separate process with a non-blocking `flock` on `.git/chitty/run/main-checkout.lock`, as `TestMainCheckoutLockReentry` does. Write this check once as a helper.
- Run the check inside spies made with `mock.patch.object(Repo, "add", autospec=True, side_effect=Repo.add)` (and the same for `edit`), and `mock.patch("chitty.git.commit", wraps=...)` / `mock.patch("chitty.git.remove_sources", wraps=...)`. A plain `wraps=Repo.add` drops `self`.
- Pull test: create two suggestions with `inbox.suggest(str(self.root), ...)`, as `tests/test_inbox.py` does, then call `inbox.pull` in-process.
- Import test: call `import_directory` directly (the CLI refuses a context that already has tasks, and `setUp` adds one). Write two task files into `backlog/tasks/` (the inline sample in `TestWorktreeImport.test_import_after_first_time_init` in `tests/test_import_backlog.py` shows the format) and commit them first, because `import_directory` calls `git.require_clean`.

No property test: the claim is about lock timing across real processes, and two suggestions or two imported tasks exercise every gap.

Out of scope: other batched writes inside `store.py` (they already run inside one `_all_or_nothing`), and linked worktrees, which stay unlocked.

## Acceptance Criteria

- [ ] `tests/test_main_checkout_lock.py::TestMainCheckoutLock::test_inbox_pull_holds_lock_until_commit`: with two waiting suggestions, `inbox.pull` in the main checkout has the lock held, as seen from another process, at every `Repo.add` and `Repo.edit` call after the first `Repo.add` and at the `git.commit` call; the lock is free after `pull` returns.
- [ ] `tests/test_main_checkout_lock.py::TestMainCheckoutLock::test_backlog_import_holds_lock_until_commit`: importing a `backlog/` directory with two tasks in the main checkout has the lock held, as seen from another process, at the `git.remove_sources` call and at the `git.commit` call; the lock is free after the import returns.
- [ ] Regression tests: `tests/test_main_checkout_lock.py`, `tests/test_inbox.py` and `tests/test_import_backlog.py` pass.

## History

- 2026-12-02T15:48:31Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:32Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:51Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:44Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:12:11Z plan-loop: changed owner
- 2026-12-02T20:12:11Z plan-loop to-plan → planning
- 2026-12-02T20:13:16Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T20:13:16Z plan-loop planning → cold-read
- 2026-12-02T20:14:41Z plan-loop: changed description
- 2026-12-02T20:14:41Z plan-loop cold-read → planning
- 2026-12-02T20:14:54Z plan-loop planning → to-approve
- 2026-12-02T20:41:52Z human: changed owner
- 2026-12-02T20:41:52Z human to-approve → todo
