---
title: 'Retro script: move to `src/chitty_dev/`'
status: todo
labels:
  - epic:TASK-10152
depends_on:
  - TASK-10287
  - TASK-10310
created: 2026-12-03
moved_from: TASK-AJDYQQ
---

## Description

`scripts/retro.py` holds tested logic (ticket and history parsing), but pyright does not check it, and `tests/test_retro.py` runs it by file path. Move it into the development package `src/chitty_dev/` (added by `TASK-10287`), as `TASK-10318` did for `release_version.py`.

- `git mv scripts/retro.py src/chitty_dev/retro.py`. Behaviour stays the same. Pyright is strict in `src` and reports about 67 errors in the moved file, mostly bare `dict` and `collections.Counter` without type arguments. Fix them with type annotations only.
- Update the usage line in the module docstring and the `sys.exit` usage message to `python -m chitty_dev.retro REPO [REPO ...]`.
- `tests/test_retro.py`: drop `SCRIPT`, run `[sys.executable, "-m", "chitty_dev.retro", ...]` in all three places, and keep the checks as they are.
- `scripts/README.md`, section "Retro numbers": give the command as `.venv/bin/python -m chitty_dev.retro REPO [REPO ...]`.

No new property test: the code only moves, and the existing tests cover it.

Out of scope: changing any retro figures, and new unit tests for the parsing functions.

## Acceptance Criteria

- [ ] `git ls-files scripts/retro.py` and `git grep -n 'scripts/retro' -- tests scripts src` print nothing.
- [ ] `.venv/bin/python -m chitty_dev.retro .` exits 0 and prints a `## chitty` heading.
- [ ] Regression tests: `.venv/bin/pytest tests/test_retro.py` passes, and `make check` passes.

## History

- 2026-12-03T23:21:26Z plan-loop → backlog
- 2026-12-03T23:23:18Z plan-loop: renumbered from TASK-AJDYQQ
- 2026-12-11T23:37:46Z witty-amber-marten: changed notes
- 2026-12-11T23:37:46Z witty-amber-marten backlog → to-plan
- 2026-12-12T12:04:32Z plan-loop: changed owner
- 2026-12-12T12:04:32Z plan-loop to-plan → planning
- 2026-12-12T12:05:03Z plan-loop: changed description, acceptance criteria
- 2026-12-12T12:05:05Z plan-loop planning → cold-read
- 2026-12-12T12:05:35Z plan-loop: cold read
- 2026-12-12T12:05:36Z plan-loop cold-read → planning
- 2026-12-12T12:05:41Z plan-loop: replaced notes
- 2026-12-12T12:05:41Z plan-loop planning → to-approve
- 2026-12-12T15:05:09Z human to-approve → todo
- 2026-12-12T17:05:56Z lively-bronze-quail: changed owner
