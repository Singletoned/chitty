---
title: Warn in `chitty check` when the managed guide block does not match the workflow
status: done
created: 2026-11-28
moved_from: TASK-G7A5JV
---

## Description

`chitty init` must be re-run after `workflow` changes in `chitty.toml`, because the runner and tickets workflows get different managed blocks in `AGENTS.md` (`managed_guide(workflow)` in `src/chitty/store.py`). Nothing says so: in sump an agent found out only by reading the block.

Change: a full `chitty check` (no paths given), in `check()` (`src/chitty/check.py`) next to `_unfinished_landed_warnings`, compares `AGENTS.md` with `_managed_agents(<its text>, <path>, <configured workflow>)`, the text `chitty init` would write. When they differ it adds one `Problem(<repo root>/AGENTS.md, "the Chitty guide block does not match workflow = \"<workflow>\"; re-run chitty init", "warning")`. When `_managed_agents` raises `ManagedGuideError`, the warning is that error's message. No warning when `AGENTS.md` is missing or has no Chitty block; never an error.

## Acceptance Criteria

- [x] New tests in `tests/test_guide_workflow_block.py` (using `WorkflowCase.set_workflow`): after `chitty init`, changing `workflow` makes `chitty check` print the warning above and exit 0; after `chitty init` again it is gone; an `AGENTS.md` with no Chitty block gives no warning. The first fails today.

## Plan

Add full-check guide validation using the existing managed block parser and renderer; test workflow changes, reinitialisation, missing and malformed blocks, and path-limited checks. Run the new regression test before implementing, then format and run make check.

## Notes

Regression confirmed: the workflow mismatch and damaged marker tests fail before the fix because check emits no warning.

Reviewed: Full checks warn for mismatched or malformed managed guides; focused and full checks pass.
1: pass - `.venv/bin/python -m pytest tests/test_guide_workflow_block.py -q` passed 22 tests; applying the new tests to the merge-base worktree and running `PYTHONPATH=<base>/src <branch>/.venv/bin/python -m pytest tests/test_guide_workflow_block.py::TestWorkflowBlockCheck -q` failed the mismatch and invalid-marker tests with warnings absent. `make check` passed 1452 tests.

## Summary

Full checks warn when the installed Chitty guide differs from the configured workflow or has invalid markers; missing and unmanaged guides and path-limited checks are unaffected. Regression tests failed before the fix and pass now; make check passed (1452 tests).

## History

- 2026-11-28T21:20:22Z mellow-pearl-adder → cold-read
- 2026-11-28T21:20:23Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T21:20:42Z mellow-pearl-adder: changed dependencies
- 2026-11-28T21:20:49Z mellow-pearl-adder: changed dependencies
- 2026-11-28T21:21:56Z mellow-pearl-adder cold-read → planning
- 2026-11-28T21:21:59Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T21:21:59Z mellow-pearl-adder planning → todo
- 2026-11-28T21:26:53Z mellow-pearl-adder: renumbered from TASK-G7A5JV
- 2026-11-29T00:50:00Z eager-quartz-dormouse todo → doing
- 2026-11-29T00:52:16Z eager-quartz-dormouse: wrote the plan
- 2026-11-29T00:52:34Z eager-quartz-dormouse: changed notes
- 2026-11-29T00:55:07Z eager-quartz-dormouse: changed summary
- 2026-11-29T00:56:59Z eager-quartz-dormouse doing → review
- 2026-11-29T01:02:30Z sunny-khaki-heron: changed notes; ticked acceptance criteria
- 2026-11-29T01:02:30Z sunny-khaki-heron review → done
