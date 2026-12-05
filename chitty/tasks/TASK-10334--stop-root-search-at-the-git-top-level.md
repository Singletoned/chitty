---
title: Stop root search at the Git top level
status: done
created: 2026-12-04
---

## Description

Chitty commands run inside a nested Git repository with no Chitty configuration use the enclosing Chitty project. On 2026-12-04 this made three autocommits on an outer plan branch from a scratch repo in its ignored `tmp/`.

Change `search_root` in `src/chitty/config.py` (used by `find_root`, `repository_guide` and `chitty add`): walk up from the start directory and, at each level, first return it if it has Chitty configuration (`config_source`), then stop and return `None` if it holds `.git` (a directory, or a file as in worktrees and submodules). So the search never leaves the Git repository it starts in. Outside any Git repository the walk is unchanged. `CHITTY_ROOT` still takes precedence.

Intended effects: inside a nested repo or a submodule without its own configuration, `find_root` now fails with its "run `chitty init`" error and `repository_guide` gives the full guide. Worktrees of a Chitty repository are unaffected, because each checkout holds the committed configuration.

Out of scope: pruning registry entries whose path no longer exists.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_config.py::test_search_root_stays_in_its_git_repository`: over a chain of nested directories in `tmp_path`, each of which may have Chitty configuration and may have `.git` (directory or file), with a `.git` directory always at the top level so the walk ends inside `tmp_path`, `search_root(deepest)` equals the first level with configuration met walking up from the deepest level, where each level is checked for configuration before `.git` and the walk ends after the first level holding `.git`; it is `None` if the walk meets none. Use plain files, not `git init`, and unset `CHITTY_ROOT` with `monkeypatch`.
- [x] Regression tests: `tests/test_config.py::test_walks_up`, `tests/test_config.py::test_walks_up_to_pyproject_tool_table` and `tests/test_config.py::test_env_override` pass.

## Plan

Add a generated filesystem property test and verify it fails before the fix. Stop the upward search at the first Git boundary after checking that level for configuration, then run formatting, checks and tests.

## Notes

### 2026-12-05T00:10:45Z calm-khaki-heron

Before the fix, the property test failed as expected: a nested Git file without config returned the configured outer directory.

### 2026-12-05T00:25:14Z jolly-white-puffin

Reviewed: Root discovery stops at the first Git boundary after checking configuration.
1: pass - The property test passes on the branch; in a temporary merge-base worktree, `python -m pytest -q tests/test_config.py::test_search_root_stays_in_its_git_repository --hypothesis-seed=1` failed with an outer configured directory returned instead of None for a nested Git file.
2: pass - `python -m pytest -q` on the three named regression tests passed; all four targeted tests passed together.

### 2026-12-05T02:38:17Z jolly-white-puffin

Runner error (landing): landing check timed out after 3600 seconds; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10334`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10334-20261205002145800369Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-05T09:02:16Z human

Landing retry, 2026-12-05, with the person's agreement: the landing check timed out because OrbStack's VM was suspended while the Mac was in DarkWake, not because of this branch. Docker answers again; set back to `done` so the runner retries landing without another review.

## Summary

Root discovery now stops at Git boundaries after checking for configuration, while preserving the environment override. The new property test failed before the fix and passes afterward; make check and make test pass (1623 tests).

## History

- 2026-12-04T20:05:29Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:30Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:13Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:06:51Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:06:54Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:06:57Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:07:00Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:07:00Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:07:11Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:08:09Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:08:12Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:08:12Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:08:17Z sunny-fawn-kestrel planning → todo
- 2026-12-04T23:53:26Z calm-khaki-heron todo → doing
- 2026-12-05T00:02:50Z calm-khaki-heron: wrote the plan
- 2026-12-05T00:10:45Z calm-khaki-heron: changed notes
- 2026-12-05T00:17:40Z calm-khaki-heron: changed summary; ticked acceptance criteria
- 2026-12-05T00:20:39Z calm-khaki-heron: changed owner
- 2026-12-05T00:20:39Z calm-khaki-heron doing → review
- 2026-12-05T00:25:14Z jolly-white-puffin: changed notes
- 2026-12-05T00:25:14Z jolly-white-puffin review → done
- 2026-12-05T02:38:17Z jolly-white-puffin: changed notes
- 2026-12-05T02:38:17Z jolly-white-puffin done → error
- 2026-12-05T09:02:16Z human: changed notes
- 2026-12-05T09:02:16Z human error → done
