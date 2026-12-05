---
title: "`chitty run --mode plan`: replace the script loop"
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10352
  - TASK-10355
created: 2026-12-05
moved_from: TASK-FFX9N2
---

## Description

Replace `scripts/plan_loop.py run [--loop]` with `chitty run --mode plan` (parent `TASK-10157`), keeping its behaviour: resume one answered session first; stop at the waiting limit; otherwise claim the first unowned `to-plan` ticket, make its worktree, run one planning session and check its records. `chitty run --loop --mode plan` repeats through the existing `run_loop`.

- Write `run_plan(repo)` in `src/chitty/planning.py` from the script's `run()`, with `TASK-10336`'s branch-ticket handling. Keep the per-ticket session lock. `cli.py` stays thin.
- Sessions run `plan_commands.start`, and answered sessions `plan_commands.resume`, built by a new pure function `plan_command(template, session, prompt) -> list[str]` in `planning.py`: split like a shell, then `{session}` and `{prompt}` replaced in each word in one pass, so a prompt containing `{session}` stays literal. Do not use or change `render_command` in `run.py`. `AGENT_COMMAND`, `PLAN_LOOP_AGENT_COMMAND`, `agent_command` and `session_arguments` go.
- Records and locks live in `<git common dir>/chitty/plan/` (`git_common_dir` in `src/chitty/config.py`), not `var/plan-loop/`.
- The `run` command gets its own `--mode` option accepting `work`, `review` and `plan`; `next` keeps the shared `mode_option`, without `plan`. `--mode plan` cannot be combined with another `--mode`, `--owner`, `--errors` or `--ticket`.
- The `run` command in `cli.py` calls `run_plan` instead of `run()` in `run.py`, so `run.py` does not import `planning.py`. Its only preflight is that `[plan_commands]` has `start` and `resume`, an error naming what is missing. It does no triage, landing, merged-branch removal or log pruning. Nothing to plan or the waiting limit reached raises `NoNextTicket`, so it exits 3 and `--loop` keeps waiting.
- Delete `run` and `run --loop` from the script, its section in `scripts/README.md`, and their tests. Describe `--mode plan` in `docs/plan/next-action-and-runner.md`.

Out of scope: `join` and `serve` (later tickets); moving existing records from `var/plan-loop/` (the person does it once, in the trial ticket).

## Acceptance Criteria

- [ ] New test `tests/test_planning.py::test_plan_session_command`, a property test with Hypothesis: for generated `start` and `resume` templates, session IDs, and prompts that include spaces, quotes and the literal text `{session}` and `{prompt}`, `plan_command` returns a list that has each placeholder replaced in place, the prompt stays one argument, and no other word changes.
- [ ] New test `tests/test_planning.py::test_run_plan_mode_refusals`, through the `cli` fixture: `chitty run --mode plan` combined with `--mode work`, `--owner x`, `--errors` or `--ticket TASK-1` fails with a usage error, and `chitty next --mode plan` is rejected.
- [ ] New test `tests/test_planning.py::test_run_plan_needs_plan_commands`, through the `cli` fixture: in a repository with no `[plan_commands]`, `chitty run --mode plan` fails naming `plan_commands`, and a `start` command that would write a marker file never runs (set `[plan_commands]` with only `resume` and `join`).

## Plan

Move the planning attempt into planning.py, use configured shell-split session commands and common Git storage, route plan mode separately through the existing loop, and cover command rendering, refusals, preflight and session behavior. Keep the remaining script interfaces working against the new record location.

## Notes

### 2026-12-05T09:50:45Z lively-teal-puffin

Decided: plan mode with --agent or forwarded arguments -> reject them, because plan_commands selects the complete session command and silently ignoring options would mislead users. The legacy serve and resume interfaces now use the common record directory so they can still see new sessions; their replacements remain separate work. All three acceptance tests fail against the original implementation and pass with this change.

### 2026-12-05T09:58:20Z mellow-russet-badger

Reviewed: Complete diff inspected; `make check` and `make test` pass (1637 tests).
1: pass - `test_plan_session_command` passes; on the merge base with the test diff it fails with missing `plan_command`.
2: pass - `test_run_plan_mode_refusals` passes; on the merge base with the test diff it fails because `plan` is rejected outright (exit 2 instead of 1).
3: pass - `test_run_plan_needs_plan_commands` passes; on the merge base with the test diff it fails because `plan` is rejected outright (exit 2 instead of 1).

## Summary

Moved planning attempts into chitty run --mode plan with configured session commands and Git-common records and locks. Preserved legacy serve and resume access, added CLI and end-to-end coverage, and verified make check and make test.

## History

- 2026-12-05T08:52:14Z witty-silver-jay → planning
- 2026-12-05T08:53:11Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:14Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:55:51Z witty-silver-jay cold-read → planning
- 2026-12-05T08:55:54Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-FFX9N2
- 2026-12-05T09:42:38Z lively-teal-puffin todo → doing
- 2026-12-05T09:44:50Z lively-teal-puffin: wrote the plan
- 2026-12-05T09:50:45Z lively-teal-puffin: changed notes
- 2026-12-05T09:51:01Z lively-teal-puffin: changed summary
- 2026-12-05T09:52:49Z lively-teal-puffin: changed owner
- 2026-12-05T09:52:49Z lively-teal-puffin doing → review
- 2026-12-05T09:58:20Z mellow-russet-badger: changed notes
- 2026-12-05T09:58:20Z mellow-russet-badger review → done
