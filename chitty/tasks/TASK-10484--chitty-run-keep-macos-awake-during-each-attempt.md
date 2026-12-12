---
title: '`chitty run`: keep macOS awake during each attempt'
status: planning
labels:
  - epic:TASK-10153
  - owner:plan-loop
priority: high
created: 2026-12-12
moved_from: TASK-YBPRNP
---

## Description

On macOS, `chitty run` lets the Mac go to idle sleep. On 2026-12-11 in circuitry, a `chitty run --loop` slept at 01:28 and Docker froze until morning. The agent ran in short wake windows, saw checks time out, blocked a ticket for a false Docker fault, and a second ticket was left in `doing`.

Change: on macOS, a `chitty run` attempt keeps the Mac awake for its whole life by starting `caffeinate -i -w <own pid>`, which exits by itself when that process ends. Elsewhere, do nothing.

The `--loop` process itself must not hold the Mac awake: it never ends, so the Mac would never sleep. `run_loop` (`src/chitty/run.py`) already runs each attempt as a fresh `chitty run` child process, so each attempt holds the Mac awake and the Mac may sleep in the 60-second wait between attempts.

- Add to `src/chitty/run.py`:
  - pure `keep_awake_command(platform: str, pid: int) -> list[str] | None`: `["caffeinate", "-i", "-w", str(pid)]` when `platform == "darwin"`, else `None`.
  - `keep_awake()`: starts that command for `sys.platform` and `os.getpid()` with `subprocess.Popen`, at most once per process, and returns the process (or `None`).
- In the `run` command in `src/chitty/cli.py`, call `keep_awake()` only on the path that runs one attempt, after the `--loop` branch that calls `run_loop`.
- A missing `caffeinate` on macOS raises loudly (it ships at `/usr/bin/caffeinate`); do not catch it.

Out of scope: spotting "machine slept" in check output; lid-close sleep (`-i` covers idle sleep only); ending `--loop` when idle (a separate ticket).

## Acceptance Criteria

- [ ] Property test `tests/test_run_keep_awake.py::test_keep_awake_command` (Hypothesis): for any positive pid and any platform string (the strategy must include `"darwin"` itself), `keep_awake_command` returns `["caffeinate", "-i", "-w", str(pid)]` exactly when the platform is `darwin`, else `None`.
- [ ] Test `tests/test_run_keep_awake.py::test_keep_awake_starts_once`, on any platform: with `sys.platform` set to `darwin` and `subprocess.Popen` replaced by a recorder (pytest `monkeypatch`, with the once-guard reset), two `keep_awake()` calls start exactly one process, with args `["caffeinate", "-i", "-w", str(os.getpid())]`, and both return it; with `sys.platform` set to `linux`, nothing starts and both return `None`.
- [ ] Test `tests/test_run_keep_awake.py::test_run_command_keeps_awake` replaces `keep_awake` as used by `chitty.cli` with a recorder (pytest `monkeypatch`). In a repository with no tickets, invoking `run` and invoking `run --mode plan` through the CLI test runner each call it exactly once; invoking `run --loop` with `run_loop` replaced by a stub that returns `0` calls it zero times.

## History

- 2026-12-12T11:17:55Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:55Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:13Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:13Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-YBPRNP
- 2026-12-12T11:37:55Z plan-loop: changed owner
- 2026-12-12T11:37:55Z plan-loop to-plan → planning
- 2026-12-12T11:38:41Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:38:47Z plan-loop planning → cold-read
- 2026-12-12T11:39:09Z plan-loop: cold read
- 2026-12-12T11:39:10Z plan-loop cold-read → planning
- 2026-12-12T11:39:26Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:39:28Z plan-loop planning → cold-read
- 2026-12-12T11:39:47Z plan-loop: cold read
- 2026-12-12T11:39:48Z plan-loop cold-read → planning
- 2026-12-12T11:39:54Z plan-loop: changed acceptance criteria
- 2026-12-12T11:39:54Z plan-loop planning → to-approve
- 2026-12-12T11:50:05Z plucky-zinc-wren: changed notes
- 2026-12-12T11:50:05Z plucky-zinc-wren to-approve → to-plan
- 2026-12-12T11:50:07Z plucky-zinc-wren to-plan → planning
- 2026-12-12T11:50:28Z plucky-zinc-wren: replaced notes; changed title, description
- 2026-12-12T11:50:30Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:50:59Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:51:19Z plucky-zinc-wren: cold read
- 2026-12-12T11:51:19Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:51:36Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:51:37Z plucky-zinc-wren: changed acceptance criteria
- 2026-12-12T11:51:40Z plucky-zinc-wren planning → cold-read
- 2026-12-12T11:51:57Z plucky-zinc-wren: cold read
- 2026-12-12T11:51:58Z plucky-zinc-wren cold-read → planning
- 2026-12-12T11:52:22Z plucky-zinc-wren planning → todo
- 2026-12-12T11:57:45Z plucky-zinc-wren todo → planning
