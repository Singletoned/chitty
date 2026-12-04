---
title: Stop root search at the Git top level
status: todo
created: 2026-12-04
---

## Description

Chitty commands run inside a nested Git repository with no Chitty configuration use the enclosing Chitty project. On 2026-12-04 this made three autocommits on an outer plan branch from a scratch repo in its ignored `tmp/`.

Change `search_root` in `src/chitty/config.py` (used by `find_root`, `repository_guide` and `chitty add`): walk up from the start directory and, at each level, first return it if it has Chitty configuration (`config_source`), then stop and return `None` if it holds `.git` (a directory, or a file as in worktrees and submodules). So the search never leaves the Git repository it starts in. Outside any Git repository the walk is unchanged. `CHITTY_ROOT` still takes precedence.

Intended effects: inside a nested repo or a submodule without its own configuration, `find_root` now fails with its "run `chitty init`" error and `repository_guide` gives the full guide. Worktrees of a Chitty repository are unaffected, because each checkout holds the committed configuration.

Out of scope: pruning registry entries whose path no longer exists.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_config.py::test_search_root_stays_in_its_git_repository`: over a chain of nested directories in `tmp_path`, each of which may have Chitty configuration and may have `.git` (directory or file), with a `.git` directory always at the top level so the walk ends inside `tmp_path`, `search_root(deepest)` equals the first level with configuration met walking up from the deepest level, where each level is checked for configuration before `.git` and the walk ends after the first level holding `.git`; it is `None` if the walk meets none. Use plain files, not `git init`, and unset `CHITTY_ROOT` with `monkeypatch`.
- [ ] Regression tests: `tests/test_config.py::test_walks_up`, `tests/test_config.py::test_walks_up_to_pyproject_tool_table` and `tests/test_config.py::test_env_override` pass.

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
