---
title: Add `chitty cold-read <ID>` to run a configured cold-read command
status: planning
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

## History

- 2026-11-27T09:35:20Z mellow-amber-wren → planning
