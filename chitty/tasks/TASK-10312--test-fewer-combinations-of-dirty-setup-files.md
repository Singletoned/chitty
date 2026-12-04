---
title: Test fewer combinations of dirty setup files
status: planning
owner: plan-loop
created: 2026-12-03
---

## Description

`tests/test_setup_upgrade_dirty.py::test_nonempty_subsets` takes about 6 s alone, 11.5 s under load. It protects something users would notice: the automatic setup upgrade must not overwrite or commit uncommitted edits to `chitty.toml`, `AGENTS.md`, `pyproject.toml` or `.gitignore`.

It builds a new repository for all 15 non-empty subsets, but `_dirty_setup_files` in `src/chitty/store.py` checks each file independently. Testing each of the four files alone, plus all four together, should give the same protection in 5 cases. Confirm that by breaking the code and seeing the smaller test fail.

## History

- 2026-12-03T23:00:01Z zesty-jade-newt → to-plan
- 2026-12-04T09:29:54Z plan-loop: changed owner
- 2026-12-04T09:29:54Z plan-loop to-plan → planning
