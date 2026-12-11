---
title: Map ticket prefixes to registered projects
status: done
labels:
  - epic:cross-project
priority: high
created: 2026-12-11
moved_from: TASK-YTBM9Y
---

## Description

Cross-project dependencies (`depends_on: PLTH-812`) need to find the project that owns a prefix, and prefixes must not be shared between projects. The mapping comes from the project registry (`registered_projects()` in `src/chitty/config.py`; `inbox_path(name)/repo` contains the owner checkout's path) plus each checkout's ticket prefix.

Change:

- New `project_prefixes() -> dict[str, list[str]]` in `src/chitty/config.py`: maps each registered project's ticket prefix to the sorted registered names using it. The ticket prefix is the default context's prefix of `load_repo_config(checkout)` (`config.contexts[config.default_context].prefix`), so older configurations without a top-level `prefix` work. `old_prefixes` never count. A registration with no owner file, an empty owner path, a checkout that no longer exists, or a checkout where `config_source` finds no configuration is skipped; an invalid configuration raises its usual error.
- Whole-repository `chitty check` (not path-limited) adds a `Problem` with severity `warning`, on this repository's configuration file, when other registered projects use this repository's prefix. Other projects are the names for that prefix minus this repository's own `project` name: `prefix TASK is also used by echonomicon, plinth; choose a unique prefix (see chitty init)`. It is a warning, not an error, because every project uses `TASK` today.

## Acceptance Criteria

- [x] `tests/test_config.py::test_project_prefixes`: with a temporary `XDG_DATA_HOME`, registered checkouts using `PLTH`, `ECHO` and `ECHO` (one configured only through `default_context`, with no top-level `prefix`, and one with `TASK` in `old_prefixes`), plus one registration whose checkout was deleted, one with no owner file, one with an empty owner path and one whose checkout has no Chitty configuration, `project_prefixes()` returns `{"PLTH": ["plinth"], "ECHO": ["echo-a", "echo-b"]}` whatever order the registrations were made in; with a registered checkout whose `chitty.toml` is invalid it raises that configuration's error.
- [x] `tests/test_check.py::test_check_warns_about_shared_prefix`: in registered checkout `echo-a`, whole-repository `chitty check` prints `prefix ECHO is also used by echo-b; choose a unique prefix (see chitty init)` as a warning and exits 0, and `chitty check --json` includes it with severity `warning`; `chitty check` given one ticket path omits it; with distinct prefixes there is no prefix warning.

## Plan

Build the prefix index from valid registered owner checkouts, then add a whole-repository check warning for other registered names sharing the default context prefix. Cover registry edge cases and CLI text, JSON, and path-limited behavior with isolated tests.

## Notes

### 2026-12-11T23:28:59Z friendly-lilac-newt

The two focused tests failed before implementation: project_prefixes was absent and check emitted no shared-prefix warning. After implementation, fixture configs initially lacked required format; corrected fixtures and both tests pass.

### 2026-12-11T23:35:23Z intrepid-hazel-heron

Reviewed: make check and both focused tests pass.
1: pass - test_project_prefixes covers registry cases and invalid TOML; on the merge base with branch tests and PYTHONPATH=src, pytest fails with AttributeError: project_prefixes absent.
2: pass - test_check_warns_about_shared_prefix covers text, JSON, path and distinct prefixes; on the merge base with branch tests and PYTHONPATH=src, pytest fails because the warning is absent.

## Summary

Indexed current prefixes from registered, configured owner checkouts and warn on shared prefixes during whole-repository checks. Added registry edge-case and CLI coverage; make check and make test pass (1931 tests).

## History

- 2026-12-11T23:12:30Z youthful-russet-wren → planning
- 2026-12-11T23:13:46Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:14:15Z youthful-russet-wren: cold read
- 2026-12-11T23:14:16Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:16:15Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:16:56Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:17:17Z youthful-russet-wren: cold read
- 2026-12-11T23:17:17Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:19:18Z youthful-russet-wren: changed description
- 2026-12-11T23:19:19Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:19:59Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:20:31Z youthful-russet-wren: cold read
- 2026-12-11T23:20:32Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:22:55Z youthful-russet-wren planning → todo
- 2026-12-11T23:23:02Z youthful-russet-wren: renumbered from TASK-YTBM9Y
- 2026-12-11T23:23:18Z friendly-lilac-newt todo → doing
- 2026-12-11T23:25:26Z friendly-lilac-newt: ran work with agent_command
- 2026-12-11T23:25:38Z friendly-lilac-newt: wrote the plan
- 2026-12-11T23:28:59Z friendly-lilac-newt: changed notes, summary
- 2026-12-11T23:31:10Z friendly-lilac-newt: changed owner
- 2026-12-11T23:31:10Z friendly-lilac-newt doing → review
- 2026-12-11T23:34:23Z intrepid-hazel-heron: ran review with agent_command
- 2026-12-11T23:35:23Z intrepid-hazel-heron: changed notes; ticked acceptance criteria
- 2026-12-11T23:35:23Z intrepid-hazel-heron review → done
