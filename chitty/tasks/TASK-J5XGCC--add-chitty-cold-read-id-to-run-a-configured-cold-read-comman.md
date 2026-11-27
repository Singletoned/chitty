---
title: Add `chitty cold-read <ID>` to run a configured cold-read command
status: cold-read
priority: medium
created: 2026-11-27
provisional: true
---

## Description

### Why

Decided (the person, 2026-11-27): each repository should be able to choose the cold-read reader (a model, harness and account), since one is not always right. Today a planner starts a reader by hand: a Claude subagent, or a Pi command it assembles itself with `PATH`, account and prompt (see the trial note in `AGENTS.md`). That is a judgement-free step an agent repeats and can get wrong.

### Change

- `RepoConfig` (`src/chitty/config.py`) gets an optional `cold_read_command: str | None = None`. Document it in the example block of `docs/plan/config.md`: `# cold_read_command = "pi -p {prompt}" # run by chitty cold-read`.
- A new command `chitty cold-read ID [DOUBTS]` in `src/chitty/cli.py`, thin: it calls a new `cold_read(repo, task_id, doubts)` in `src/chitty/run.py` and exits with the code it returns. `doubts` is the optional text, or `None`.
- `cold_read`:
  - Unset setting: raise `ChittyError` naming `cold_read_command`. A command none of whose words contains `{prompt}`: raise `ChittyError` naming `cold_read_command` and `{prompt}`.
  - Prompt: `guide("cold-read", task_id, directory=repo.root, workflow=repo.config.workflow)`, which already refuses unless the ticket is `cold-read` in this checkout. With `doubts`, append a blank line and `The planner doubts: <doubts>`.
  - Split the command with `shlex.split` and expand it with `render_command(words, "cold-read", str(task_id), prompt)`.
  - Run it in `repo.root` with `command_environment()`, plus `_agent_path` on a temporary directory so the reader's `chitty` is this checkout's, as `chitty run` does. Its stdout and stderr pass through; return its exit code.
  - It writes nothing and changes no status.

Out of scope: MCP; a timeout; the plan guide's wording (separate ticket).

No property test: one external process with a fixed command shape.

Stub `cold_read` (raising `NotImplementedError`) and register the command first, so the tests fail on behaviour, not import.

## Acceptance Criteria

- [ ] In a new `tests/test_cold_read_command.py` (a `CliTestCase`; add the ticket with `chitty add ... -s cold-read`), `cold_read_command` runs a small Python script (`sys.executable` and a script path, then `{id}` and `{prompt}`) that prints `FINDINGS`, records its arguments, and records which `chitty` is first on its `PATH`. `chitty cold-read TASK-1 "the fixture"` exits 0 and its stdout contains `FINDINGS`; the recorded arguments are `TASK-1` and the output of `chitty guide cold-read TASK-1` followed by a blank line and `The planner doubts: the fixture`; that `chitty` resolves to `Path(sys.executable).parent / "chitty"`; and every file under `chitty/` is unchanged. Fails with the stub.
- [ ] In the same file: with no `cold_read_command`, and with one that has no `{prompt}`, `chitty cold-read TASK-1` exits 1 with an error naming `cold_read_command`; with the ticket in `todo` it exits 1 with the existing `is todo in this checkout, not cold-read` refusal; in none of these does the script run. A script that exits 3 makes `chitty cold-read` exit 3. Fails with the stub. `make check` passes.

## History

- 2026-11-27T09:35:20Z mellow-amber-wren → planning
- 2026-11-27T09:35:36Z mellow-amber-wren: changed acceptance criteria
- 2026-11-27T09:35:42Z mellow-amber-wren planning → cold-read
