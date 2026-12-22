---
title: Remove "context" from help, messages and docs
status: done
depends_on:
  - TASK-10597
created: 2026-12-21
moved_from: TASK-SK54QR
---

## Description

Contexts were removed by "Remove contexts (parent)" (`TASK-262`): a repository keeps its tickets in `chitty/tasks/`, and `[contexts.*]` settings are ignored. Help, messages and docs still mention contexts, which suggests a feature that no longer exists.

Reword them to say what they mean now: the ticket folder `chitty/tasks/`, the configured `prefix`, or nothing at all ("List tasks", not "List tasks in every context"). Behaviour, exit codes and JSON do not change.

- **CLI help:** the top-level help, `add`, `check` and `renumber`.
- **MCP tool descriptions:** `list` and `check`.
- **Messages** in `src/chitty/`:
  - `cli.py`: `no tasks: contexts=tasks; statuses=...` becomes `no tasks: statuses=...`.
  - `check.py`: `not a task file in any chitty context`.
  - `store.py`: `no context ... has prefix`, `no context ... (known: ...)`, `no unused provisional ID in context`, `is not a task file in a context of this repository`, `unexpected directory in a chitty context` and `does not belong in context`.
  - `config.py`: `is used by more than one context or repeated`.
- **Docs:** `README.md`, `docs/reference.md` and `docs/plan/`, including the "Contexts" section of `docs/plan/config.md`. `docs/plan/task-file.md` and `docs/plan/dependencies.md` also describe a `move` command that no longer exists; `chitty renumber` sets `moved_from`.

This waits for "Read tickets only from `chitty/tasks/`" (`TASK-10597`), which removes some of this text and changes the same docs. Skip anything it has already removed.

Keep:

- Text about old settings or upgrading: the `contexts.toml is ignored` warning, the `contexts.<name>: ignored keys` warning, `removed <key> (ignored since contexts were removed)`, errors about `default_context` and `[contexts]`, and the docs that explain these.
- Other meanings of the word: an agent's or reader's context, `context-mode`, and the `{context}` placeholder of `error_reporter`.

Out of scope: names, comments and docstrings that only developers see (`TASK-10574`), and `CHANGELOG.md`.

## Acceptance Criteria

- [ ] `tests/test_context_wording.py::test_help_and_tool_descriptions_do_not_mention_contexts` checks the full `--help` text of `chitty` and every subcommand, and the description of every MCP tool. None contains "context" in any case. No property test: the commands and tools are a fixed set, and the test covers them all.
- [ ] The existing tests that check the old messages expect the new wording and pass, such as `test_check.py`, `test_cli.py` and `test_renumber.py` in `tests/`. `make check test` passes.
- [ ] Every line that `git grep -niw -e context -e contexts -- README.md docs` still prints is one of the uses listed under "Keep". So is every message to users that still says "context" in `src/chitty/`.

## Plan

Add a fixed-set CLI and MCP wording regression test, update user-visible messages and their existing assertions, then revise current documentation while preserving upgrade and agent-context references. Run formatting, checks and tests before handoff.

## Notes

### 2026-12-22T18:29:01Z upbeat-fawn-dormouse

Regression test failed before the fix: test_help_and_tool_descriptions_do_not_mention_contexts found context in top-level help.

### 2026-12-22T18:52:04Z intrepid-khaki-eel

Reviewed: User-facing wording and exhaustive help coverage meet the criteria.
1: pass - make check test passes; applying tests/test_context_wording.py at merge base and running .venv/bin/pytest -q tests/test_context_wording.py fails on top-level help containing context.
2: pass - make check test: 2373 passed, 791 subtests passed; existing message assertions updated.
3: pass - inspected git grep -niw -e context -e contexts -- README.md docs and src/chitty occurrences; remaining user-facing uses concern upgrades, agent context, or error reporter context.

## Summary

Reworded CLI help, diagnostics and documentation for the single ticket folder while preserving upgrade references. Added exhaustive CLI and MCP description coverage; confirmed it failed before the fix. make check test passes (2373 tests, 791 subtests).

## History

- 2026-12-21T19:41:10Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T19:41:18Z friendly-violet-yellowhammer: renumbered from TASK-SK54QR
- 2026-12-21T22:48:18Z plan-loop to-plan → planning
- 2026-12-21T22:49:24Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-21T22:49:26Z plan-loop planning → cold-read
- 2026-12-21T22:49:57Z plan-loop: cold read
- 2026-12-21T22:49:58Z plan-loop cold-read → planning
- 2026-12-21T22:50:10Z plan-loop planning → to-approve
- 2026-12-21T23:26:59Z human to-approve → todo
- 2026-12-22T18:22:24Z upbeat-fawn-dormouse todo → doing
- 2026-12-22T18:28:11Z upbeat-fawn-dormouse: ran work with agent_command
- 2026-12-22T18:28:28Z upbeat-fawn-dormouse: wrote the plan
- 2026-12-22T18:29:01Z upbeat-fawn-dormouse: changed notes
- 2026-12-22T18:36:38Z upbeat-fawn-dormouse: changed summary
- 2026-12-22T18:39:29Z upbeat-fawn-dormouse: changed owner
- 2026-12-22T18:39:29Z upbeat-fawn-dormouse doing → review
- 2026-12-22T18:46:09Z intrepid-khaki-eel: ran review with agent_command
- 2026-12-22T18:52:04Z intrepid-khaki-eel: changed notes
- 2026-12-22T18:52:04Z intrepid-khaki-eel review → done
