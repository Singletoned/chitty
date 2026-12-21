---
title: '`chitty add`: default to `to-plan` with the runner'
status: todo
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

- [ ] New test `tests/test_workflow_commands.py::test_add_default_status`: with no status given, `chitty add` and the MCP `add` tool both create a `to-plan` ticket under `workflow = "runner"` and a `todo` ticket under `workflow = "tickets"`. In both workflows, an explicit `backlog`, `to-plan`, `planning` or `todo` is kept.
- [ ] New test `tests/test_workflow_commands.py::test_add_names_next_step`: under `runner`, `chitty add` without `-s` prints a line naming `to-plan` and `chitty guide plan` on stderr, and only the usual `added` line on stdout. Stderr is empty with `-s to-plan`, with `--json`, and under `tickets`.
- [ ] Regression tests: `tests/test_next.py::test_run_check_failure_on_todo_ticket_files_fix` passes with its assertions unchanged, so the runner still picks its own "`main` fails the check" ticket next. The rest of `make test` passes.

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
