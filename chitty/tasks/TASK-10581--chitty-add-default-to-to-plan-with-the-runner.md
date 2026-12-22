---
title: '`chitty add`: default to `to-plan` with the runner'
status: done
labels:
  - needs-minor
priority: high
difficulty: medium
created: 2026-12-21
moved_from: TASK-JSRTDV
---

## Description

In a repository with the `runner` workflow, `chitty add` without `-s` creates a `todo` ticket, so `chitty run` can start work on a ticket nobody has planned or cold-read. In echonomicon on 2026-12-21, an agent asked for five feature tickets mid-session filed them all as `todo`. Nothing in the command's help or output mentioned planning.

Change the status used when none is given:

- `workflow = "runner"`: `to-plan`.
- `workflow = "tickets"`: `todo`, as today. That workflow has no planner or runner, and it is what the `README.md` quick start uses.

This applies to `chitty add` and the MCP `add` tool, on every branch and for every owner. Decide the default in one place that both use. A status given explicitly always wins.

When `chitty add` has used the `to-plan` default, it also prints one line to stderr, so stdout does not change. The line says the ticket is in `to-plan` waiting for a planner, and that `chitty guide plan` explains how to plan it now. It is not printed with `--json`.

Also change:

- The help for `chitty add` and the description of the MCP `add` tool, which both say `todo`: state both defaults.
- `_file_main_check_failure` in `src/chitty/run.py`, which files a ticket when `main` fails its check, gives no status: make it ask for `todo`, so the runner can work on it straight away.
- `src/chitty/roles/triage.md`: its `chitty add -l bug` is meant to make a `todo` ticket, so add `-s todo`.
- `docs/reference.md` and `docs/plan/cli.md`: state the default for each workflow.

The work and review guides tell agents to file follow-ups with `chitty add --depends-on <ID>`. Those will now start in `to-plan`, which is intended, so leave these guides alone.

The shared test config uses the `runner` workflow, so roughly 100 existing tests that expect `todo` will fail. Give their `add` calls an explicit `todo`; do not change what they check.

Out of scope: refusing or warning about an explicit `-s todo`; printing renumbered IDs (`TASK-10579`).

No property test: there are two workflows and a short fixed list of statuses, all tested.

## Acceptance Criteria

- [x] New test `tests/test_workflow_commands.py::test_add_default_status`: with no status given, `chitty add` and the MCP `add` tool both create a `to-plan` ticket under `workflow = "runner"` and a `todo` ticket under `workflow = "tickets"`. In both workflows, an explicit `backlog`, `to-plan`, `planning` or `todo` is kept.
- [x] New test `tests/test_workflow_commands.py::test_add_names_next_step`: under `runner`, `chitty add` without `-s` prints a line naming `to-plan` and `chitty guide plan` on stderr, and only the usual `added` line on stdout. Stderr is empty with `-s to-plan`, with `--json`, and under `tickets`.
- [x] Regression tests: `tests/test_next.py::test_run_check_failure_on_todo_ticket_files_fix` passes with its assertions unchanged, so the runner still picks its own "`main` fails the check" ticket next. The rest of `make test` passes.

## Plan

Resolve omitted statuses in Repo.add from the target workflow, keep explicit statuses, and add the CLI-only planning hint. Cover both front ends and output, preserve existing tests with explicit todo, update the runner and documentation, then run checks and tests.

## Notes

### 2026-12-22T09:42:18Z youthful-khaki-badger

The new default and hint tests failed on the original code (todo instead of to-plan; empty stderr), then passed after the fix. A mechanical test update accidentally passed CLI arguments to TextRepo.compare_option; Hypothesis exposed TypeError for text="1". Correcting the update.

### 2026-12-22T10:02:09Z witty-hazel-otter

Reviewed: Defaults and planning hint match both workflows; documentation and runner handling are consistent.
1: pass - test_add_default_status passes in make test; on merge base with branch test applied and PYTHONPATH pointing to base src, pytest fails with todo != to-plan.
2: pass - test_add_names_next_step passes in make test; on the same base, pytest fails because stderr is empty.
3: pass - make test: 2322 passed, 791 subtests passed; test_next.py is unchanged. make check passes.

## Summary

Runner additions now default to to-plan across CLI and MCP, with a CLI planning hint; tickets workflow remains todo. Explicit statuses and runner check-failure tickets stay unchanged. Updated existing tests and documentation. make check and make test passed (2322 tests); new tests failed before the fix and passed afterward.

## History

- 2026-12-21T20:41:53Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:53Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:28Z quick-zinc-ibis: changed title, priority, notes
- 2026-12-21T20:47:28Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-JSRTDV
- 2026-12-21T21:52:55Z plan-loop to-plan → planning
- 2026-12-21T21:59:01Z plan-loop: replaced notes; changed title, labels, difficulty, description, acceptance criteria
- 2026-12-21T21:59:01Z plan-loop planning → cold-read
- 2026-12-21T21:59:46Z plan-loop: cold read
- 2026-12-21T21:59:51Z plan-loop cold-read → planning
- 2026-12-21T22:00:10Z plan-loop planning → to-approve
- 2026-12-21T23:22:36Z human to-approve → todo
- 2026-12-22T09:26:56Z youthful-khaki-badger todo → doing
- 2026-12-22T09:31:20Z youthful-khaki-badger: ran work with agent_command
- 2026-12-22T09:31:37Z youthful-khaki-badger: wrote the plan
- 2026-12-22T09:42:18Z youthful-khaki-badger: changed notes
- 2026-12-22T09:46:05Z youthful-khaki-badger: changed summary
- 2026-12-22T09:49:07Z youthful-khaki-badger: changed owner
- 2026-12-22T09:49:07Z youthful-khaki-badger doing → review
- 2026-12-22T09:55:40Z witty-hazel-otter: ran review with agent_command
- 2026-12-22T10:02:09Z witty-hazel-otter: changed notes; ticked acceptance criteria
- 2026-12-22T10:02:09Z witty-hazel-otter review → done
