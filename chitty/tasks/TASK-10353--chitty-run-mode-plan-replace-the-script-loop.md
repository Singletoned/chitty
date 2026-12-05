---
title: "`chitty run --mode plan`: replace the script loop"
status: todo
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

## History

- 2026-12-05T08:52:14Z witty-silver-jay → planning
- 2026-12-05T08:53:11Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:14Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:55:51Z witty-silver-jay cold-read → planning
- 2026-12-05T08:55:54Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-FFX9N2
