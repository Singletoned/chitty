---
title: Test 5 dirty setup file cases, not 15
status: todo
difficulty: low
created: 2026-12-03
---

## Description

`tests/test_setup_upgrade_dirty.py::test_nonempty_subsets` takes about 6 s alone and 11.5 s under load. It guards something users would notice: the automatic setup upgrade must not overwrite or commit uncommitted edits to `chitty.toml`, `pyproject.toml`, `AGENTS.md` or `.gitignore`.

It builds a fresh Git repository for each of the 15 non-empty subsets of those files. But `_dirty_setup_files` in `src/chitty/store.py` checks each name in `SETUP_FILES` on its own, so 5 cases give the same protection: each file alone, and all four together (which also checks the warning lists every name, in `SETUP_FILES` order).

Replace it with `test_dirty_setup_file_skips_upgrade`, parametrized with `pytest.mark.parametrize` over `[(name,) for name in SETUP_FILES] + [SETUP_FILES]`, using the test file's own `SETUP_FILES` (not the store's, so the check in criterion 2 works). Each case then gets its own repository from the `repo` fixture, so the loop that deletes and rebuilds the repository goes away. Keep the existing assertions: the warning names the files, the command still makes its own one commit, `git status` shows exactly those files modified, and each file keeps its edit.

No property test: the input is a fixed set of four file names, and the 5 cases are listed here.

Out of scope: the other tests in the file, and any change to `src/chitty/store.py`.

## Acceptance Criteria

- [ ] `.venv/bin/pytest --collect-only -q tests/test_setup_upgrade_dirty.py` lists exactly 5 cases of `test_dirty_setup_file_skips_upgrade`, with ids `chitty.toml`, `pyproject.toml`, `AGENTS.md`, `.gitignore` and `all-four`, and no `test_nonempty_subsets`; all 5 pass.
- [ ] The smaller test still catches breakage, shown by two temporary edits to `src/chitty/store.py`, each reverted afterwards: removing `".gitignore"` from `SETUP_FILES` makes the `.gitignore` case fail (the all-four case fails too), and making `_dirty_setup_files` return only the first dirty name makes the all-four case fail. Record the failing cases in the review note.
- [ ] Regression tests: the other tests in `tests/test_setup_upgrade_dirty.py` (`test_untracked_pyproject`, `test_clean_setup_upgrades`, `test_unrelated_dirty_file_does_not_block_upgrade`, `test_refresh_setup_refuses_dirty_agents`) pass.

## History

- 2026-12-03T23:00:01Z zesty-jade-newt → to-plan
- 2026-12-04T09:29:54Z plan-loop: changed owner
- 2026-12-04T09:29:54Z plan-loop to-plan → planning
- 2026-12-04T09:30:37Z plan-loop: changed title, difficulty, description, acceptance criteria
- 2026-12-04T09:30:37Z plan-loop planning → cold-read
- 2026-12-04T09:31:24Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:31:24Z plan-loop cold-read → planning
- 2026-12-04T09:31:27Z plan-loop planning → to-approve
- 2026-12-05T23:59:29Z human: changed owner
- 2026-12-05T23:59:29Z human to-approve → todo
