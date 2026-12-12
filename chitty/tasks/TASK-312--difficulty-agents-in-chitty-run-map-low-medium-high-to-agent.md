---
title: 'Difficulty agents in `chitty run`: map `low`/`medium`/`high` to `[agent_commands]`'
status: dropped
labels:
  - epic:TASK-308
difficulty: medium
depends_on:
  - TASK-311
created: 2026-11-12
---

## Description

Outcome: `chitty run` picks each session's agent from the ticket's `difficulty` (TASK-311), so changing which model takes a level is a one-line config edit.

- New optional repository table `[difficulty]`: field `difficulty: dict[Literal["low", "medium", "high"], str] = {}` on `RepoConfig` (`src/chitty/config.py`, beside `agent_commands`), so any other key is a config error. Each value names an `[agent_commands]` entry. Example: `[difficulty]` / `medium = "sonnet"`.
- New pure function in `src/chitty/run.py`: `session_agent(config: RepoConfig, difficulty: str | None, mode: Literal["work", "review"], override: str | None) -> str | None`. It returns the `[agent_commands]` name to use, or `None` for `agent_command`:
  - A non-`None` `override` (from `--agent NAME`) always wins.
  - Level is the ticket's `difficulty`, or `low` when unset. A `review` session uses the next level up, capped at `high`.
  - A level with no `[difficulty]` entry gives `None`.
- `run()` calls it once after `_lock_ticket` picks the ticket and passes the result as `agent` to `_run_ticket`. Downstream code already takes `agent`, so continuations reuse it, the rebase session in `_prepare_review` uses the review level, and error repair (an `error` ticket is a `work` action) uses the work level. `--loop` passes `--agent` through to each attempt, so it needs no change.
- In `run()`, right after `main_repo.refresh_setup()` (so it sees the reloaded config), refuse when a `[difficulty]` value is not an `[agent_commands]` name, naming `difficulty.<level>` and the missing name. This applies even with `--agent`. Check it there, not at config load: names can come from the machine config, and other commands should still work on a machine that lacks one.
- `_preflight` still requires `agent_command` when `--agent` is not given, even if every level is mapped.
- Update `README.md` (the `[agent_commands]` paragraph), `docs/plan/config.md`, and the `--agent` help in `src/chitty/cli.py` ("overrides `[difficulty]`").

Out of scope: `[difficulty]` in the machine config, `chitty init` writing the table, which agent plans tickets, owned `review` tickets being taken by plain `chitty run` (TASK-308), and planning-guide advice (TASK-313). `work_model`/`review_model` keep working as now.

## Acceptance Criteria

- [ ] New property test `tests/test_session_agent.py::TestSessionAgent` (Hypothesis) calls `session_agent` with varied `[difficulty]` maps (any subset of levels mapped), difficulty (including `None`), mode (`work`, `review`) and override (including `None`): a set override is always returned; otherwise the result is the map entry (or `None` when absent) for the ticket level (`low` when unset), moved one level up for `review` and capped at `high`.
- [ ] New tests in `tests/test_run_model_defaults.py::TestRunModelDefaults`, using its `run_ticket` helper and fake agent (which writes its invocation to a file): with `[difficulty]` mapping `low` and `medium` to different `[agent_commands]` entries, a `todo` ticket with no difficulty runs the `low` command, a `review` ticket with no difficulty runs the `medium` command, and `--agent chosen` runs `chosen` for either.
- [ ] New test in `tests/test_next.py`, next to the existing `run --agent missing` test: `chitty run` with `[difficulty]` naming a command not in `[agent_commands]` exits 1, and stderr contains `difficulty.<level>` and the missing name.
- [ ] New test in `tests/test_config.py`: a `[difficulty]` table with a key other than `low`, `medium` or `high` makes `load_repo_config` raise `ChittyError` naming the bad key.

## Notes

### 2026-12-02T22:45:02Z human

Sent back to backlog from planning. Planner's summary:

A new `[difficulty]` table in the repository config maps `low`, `medium` and `high` to names in `[agent_commands]`.
`chitty run` uses it to choose each session's agent: work runs at the ticket's level (`low` when unset) and review runs one level higher, capped at `high`.
`--agent NAME` still overrides it, and a level with no entry falls back to `agent_command`.
A pure function, `session_agent`, holds the rule and gets a property test. `chitty run` refuses to start if a level names a command that does not exist.

## Summary

Backlog triage 2026-12-11, agreed with the person: the person chose not to pick agents by `difficulty`; owner labels and model defaults cover agent choice.

## History

- 2026-11-12T21:44:05Z kind-yellow-vole → backlog
- 2026-11-12T22:13:16Z kind-yellow-vole: changed description
- 2026-12-01T16:40:51Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:04:51Z plan-loop: changed owner
- 2026-12-01T23:04:51Z plan-loop to-plan → planning
- 2026-12-01T23:06:01Z plan-loop: changed title, difficulty, description
- 2026-12-01T23:06:04Z plan-loop: changed acceptance criteria
- 2026-12-01T23:06:07Z plan-loop: changed acceptance criteria
- 2026-12-01T23:06:10Z plan-loop: changed acceptance criteria
- 2026-12-01T23:06:16Z plan-loop planning → cold-read
- 2026-12-01T23:07:41Z plan-loop: changed description
- 2026-12-01T23:07:41Z plan-loop cold-read → planning
- 2026-12-01T23:07:43Z plan-loop: changed acceptance criteria
- 2026-12-01T23:07:53Z plan-loop planning → cold-read
- 2026-12-01T23:08:53Z plan-loop: replaced notes
- 2026-12-01T23:08:53Z plan-loop cold-read → to-approve
- 2026-12-02T22:45:02Z human: changed owner, notes
- 2026-12-02T22:45:02Z human to-approve → backlog
- 2026-12-12T00:09:04Z witty-amber-marten: changed summary
- 2026-12-12T00:09:04Z witty-amber-marten backlog → dropped
