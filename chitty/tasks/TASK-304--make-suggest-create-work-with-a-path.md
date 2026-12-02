---
title: Make suggest --create work with a path
status: done
labels:
  - epic:TASK-635
  - quick-win
created: 2026-11-12
---

## Description

`chitty suggest --create ~/.dotfiles "title"` fails with `no Chitty configuration in /Users/.../.dotfiles`. In `suggest()` in `src/chitty/inbox.py`, a `PROJECT` that looks like a path (`_is_project_path`) must already have Chitty configuration, so `--create` is ignored. `--create` only works with a bare name. The `--create` help in `src/chitty/cli.py` says "Create an inbox for a non-Chitty project", which suggests a path should work.

Change: when `PROJECT` is a path to an existing directory with no Chitty configuration (`config_source(target) is None` in `src/chitty/config.py`) and `--create` is given, register the inbox under the name `chitty init` would give that directory, `_default_project(target.resolve().name)` in `src/chitty/store.py` (resolve first so `.` and `..` get a real name), with the directory as its owner: `register_project(name, target)`. A later `chitty init` there (`init_repo`, which calls `register_project` near the end) derives the same name and registers the same directory, so `chitty inbox --pull` there finds the suggestion.

Validate at the boundary:

- A path that is not an existing directory fails with a `ChittyError` saying the path is not a directory, with or without `--create`, and creates no inbox.
- A path with no configuration and no `--create` fails with `no Chitty configuration in <path>; use --create`. Raise these in `suggest()` by checking `config_source(target)` before `load_repo_config`; leave `load_repo_config` and its other callers alone.
- `_default_project` and `register_project` keep their own errors (no derivable name; name owned by another live repository).

Paths that already have Chitty configuration behave as now; `--create` makes no difference to them.

Out of scope: `resolve_project` and `--withdraw` with a path, the MCP `suggest` tool (it calls the same `suggest()`, so it gains this for free), and guide wording.

## Acceptance Criteria

- [x] Property test `tests/test_property_inbox.py::TestInboxProperties::test_create_with_path_registers_init_name` (Hypothesis): for generated directory names (printable ASCII except `/`, 1 to 40 characters, at least one letter or digit), `suggest(str(directory), ..., create=True, ...)` on a new, empty directory with no Chitty configuration returns a path whose parent is `inbox_path(_default_project(directory.resolve().name))`, and that inbox's `repo` file holds `directory.resolve()`. Different names can map to the same project name, so each example makes its own directory and then removes the suggestion file, the `repo` file and the inbox directory, as `test_resolve_and_list_project_names` does.
- [x] Test `tests/test_inbox.py::TestInbox::test_create_with_path_is_pulled_after_init`: in a new directory with `git init` run and no Chitty configuration, `suggest` with the path and `create=True`, then `init_repo(directory, False, None)`, then `pull` on `Repo(directory, load_repo_config(directory))` returns one task ID, and that task's title is the suggestion title. Test `tests/test_inbox.py::TestInbox::test_create_with_dot_uses_directory_name`: with the process working directory changed to a fresh directory with no configuration, `suggest(".", ..., create=True, ...)` returns a path whose parent is `inbox_path(_default_project(directory.name))`.
- [x] Test `tests/test_inbox.py::TestInbox::test_path_errors_without_config_or_directory`: an existing directory with no configuration and `create=False` raises `ChittyError` matching `no Chitty configuration in .*; use --create`; a missing path and a path to a file each raise `ChittyError` matching `is not a directory` for both `create` values; none of these calls adds a name to `registered_projects()`.
- [x] Regression tests: `tests/test_inbox.py::TestInbox::test_path_resolves_project_config`, `tests/test_inbox.py::TestInbox::test_unknown_project_lists_known_names_and_create` and `tests/test_inbox.py::TestInbox::test_create_writes_atomic_suggestion_with_origin` pass.

## Plan

Validate path targets before loading configuration; register unconfigured directories using the resolved init-derived name when create is enabled. Add property and integration tests, verify they fail before the fix, then run formatting and checks.

## Notes

### 2026-12-02T01:21:11Z witty-pearl-marten

Before the fix, all four new tests fail: unconfigured paths are rejected and the missing-config error lacks the create hint.

### 2026-12-02T01:31:31Z rosy-ginger-wren

Reviewed: complete diff inspected; make check passed (1552 tests).
1: pass - property test passes in make check; applying test changes to merge base and running PYTHONPATH=<base>/src .venv/bin/python -m pytest -q on the four new tests fails with no Chitty configuration.
2: pass - both integration tests pass in make check; the same merge-base run fails both with no Chitty configuration.
3: pass - boundary test passes in make check; the merge-base run fails because the error lacks the --create hint.
4: pass - all three regression tests pass in make check.

## Summary

Suggest --create now registers unconfigured directories using the init-derived name and validates path errors. Added property and integration coverage; all four new tests failed before the fix and make check passes.

## History

- 2026-11-12T21:43:28Z kind-yellow-vole → backlog
- 2026-11-12T21:43:29Z kind-yellow-vole: changed notes
- 2026-11-30T20:31:15Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:27Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:44Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:54:41Z plan-loop: changed owner
- 2026-12-01T22:54:41Z plan-loop to-plan → planning
- 2026-12-01T22:55:38Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-01T22:55:38Z plan-loop planning → cold-read
- 2026-12-01T22:56:35Z plan-loop cold-read → planning
- 2026-12-01T22:56:37Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:56:46Z plan-loop: changed acceptance criteria
- 2026-12-01T22:56:46Z plan-loop planning → cold-read
- 2026-12-01T22:57:49Z plan-loop cold-read → planning
- 2026-12-01T22:57:52Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:57:55Z plan-loop planning → to-approve
- 2026-12-01T22:59:27Z human: changed owner
- 2026-12-01T22:59:27Z human to-approve → todo
- 2026-12-02T01:18:25Z witty-pearl-marten todo → doing
- 2026-12-02T01:20:36Z witty-pearl-marten: wrote the plan
- 2026-12-02T01:21:11Z witty-pearl-marten: changed notes
- 2026-12-02T01:23:58Z witty-pearl-marten: changed summary
- 2026-12-02T01:26:00Z witty-pearl-marten doing → review
- 2026-12-02T01:31:31Z rosy-ginger-wren: changed notes; ticked acceptance criteria
- 2026-12-02T01:31:31Z rosy-ginger-wren review → done
