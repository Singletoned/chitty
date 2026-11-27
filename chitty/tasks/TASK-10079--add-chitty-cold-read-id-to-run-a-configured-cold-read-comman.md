---
title: Add `chitty cold-read <ID>` to run a configured cold-read command
status: done
priority: medium
created: 2026-11-27
moved_from: TASK-J5XGCC
---

## Description

### Why

Decided (the person, 2026-11-27): each repository should be able to choose the cold-read reader (a model, harness and account), since one is not always right. Today a planner starts a reader by hand: a Claude subagent, or a Pi command it assembles itself with `PATH`, account and prompt (see the trial note in `AGENTS.md`). That is a judgement-free step an agent repeats and can get wrong.

### Change

- `RepoConfig` (`src/chitty/config.py`) gets an optional `cold_read_command: str | None = None`. Document it in the example block of `docs/plan/config.md`: `# cold_read_command = "pi -p {prompt}" # run by chitty cold-read`.
- A new command `chitty cold-read ID [DOUBTS]` in `src/chitty/cli.py`, thin: it calls a new `cold_read(repo, task_id, doubts)` in `src/chitty/run.py` and exits with the code it returns. `doubts` is the optional text, or `None`.
- `cold_read`:
  - Unset setting: raise `ChittyError` naming `cold_read_command`. A command `shlex.split` cannot parse (it raises `ValueError`), or none of whose words contains `{prompt}`: raise `ChittyError` naming `cold_read_command`.
  - Prompt: `guide("cold-read", task_id, directory=repo.root, workflow=repo.config.workflow)`, which already refuses unless the ticket is `cold-read` in this checkout. With `doubts`, append a blank line and `The planner doubts: <doubts>`.
  - Split the command with `shlex.split` and expand it with `render_command(words, "cold-read", str(task_id), prompt)`.
  - Run it in `repo.root` with `command_environment()` (`src/chitty/commands.py`), plus `_agent_path` on a temporary directory so the reader's `chitty` is this checkout's, as `chitty run` does. Its stdout and stderr pass through; return its exit code.
  - It writes nothing and changes no status.

Out of scope: MCP; a timeout; the plan guide's wording (separate ticket).

No property test: one external process with a fixed command shape.

Stub `cold_read` (raising `NotImplementedError`) and register the command first, so the tests fail on behaviour, not import.

## Acceptance Criteria

- [x] In a new `tests/test_cold_read_command.py` (a `CliTestCase`, whose config uses the runner workflow; add the ticket with `chitty add ... -s cold-read`), `cold_read_command` runs a small Python script (`sys.executable` and a script path, then `{id}` and `{prompt}`) that prints `FINDINGS`, records its arguments, and records `os.path.realpath(shutil.which("chitty"))`. Run `chitty cold-read TASK-1 "the fixture"` as a subprocess (`Path(sys.executable).parent / "chitty"`, in the fixture root, output captured), because Click `CliRunner` does not capture a child process stdout: it exits 0 and its stdout contains `FINDINGS`; the recorded arguments are `TASK-1` and the output of `chitty guide cold-read TASK-1` followed by a blank line and `The planner doubts: the fixture`; the recorded `chitty` equals `os.path.realpath(Path(sys.executable).parent / "chitty")`; and every file under `chitty/` is unchanged. Fails with the stub.
- [x] In the same file: with no `cold_read_command`, with one that has no `{prompt}`, and with one with an unbalanced quote, `chitty cold-read TASK-1` exits 1 with an error naming `cold_read_command`, and the script does not run. Fails with the stub.
- [x] In the same file: with the ticket in `todo`, `chitty cold-read TASK-1` exits 1 with the existing `is todo in this checkout, not cold-read` refusal and the script does not run; a script that exits 3 makes `chitty cold-read` exit 3. Fails with the stub. `make check` passes.

## Plan

Register a thin CLI command and stub, add subprocess-based acceptance tests and confirm they fail, then implement configuration validation, guide rendering and reader execution using the existing runner helpers. Format, check and commit.

## Notes

Stub verification: subprocess tests failed against the registered NotImplementedError stub, including all invalid configuration cases after asserting no traceback; they pass with the implementation.

Reviewed: Complete diff inspected; make check passed (1331 tests).
1: pass - subprocess acceptance test passes; in a temporary merge-base worktree with the registered stub, pytest tests/test_cold_read_command.py failed with exit 1 instead of 0.
2: pass - invalid configuration subtests pass; against the stub all three failed due to the traceback.
3: pass - status refusal and exit-code test passes; against the stub it failed because the refusal was absent. make check passed.

## Summary

Added configurable cold-read CLI execution with checkout Chitty on PATH, prompt validation and subprocess acceptance coverage. make check passed (1329 tests).

## History

- 2026-11-27T09:35:20Z mellow-amber-wren → planning
- 2026-11-27T09:35:36Z mellow-amber-wren: changed acceptance criteria
- 2026-11-27T09:35:42Z mellow-amber-wren planning → cold-read
- 2026-11-27T09:37:06Z mellow-amber-wren: replaced notes; changed description, acceptance criteria
- 2026-11-27T09:37:06Z mellow-amber-wren cold-read → planning
- 2026-11-27T09:37:08Z mellow-amber-wren planning → todo
- 2026-11-27T09:37:19Z mellow-amber-wren: renumbered from TASK-J5XGCC
- 2026-11-27T09:57:54Z calm-hazel-badger todo → doing
- 2026-11-27T10:01:57Z calm-hazel-badger: wrote the plan
- 2026-11-27T10:09:10Z calm-hazel-badger: changed notes, summary; ticked acceptance criteria
- 2026-11-27T10:13:25Z calm-hazel-badger doing → review
- 2026-11-27T10:22:57Z able-pearl-eel: changed notes
- 2026-11-27T10:22:57Z able-pearl-eel review → done
