---
title: '`chitty run`: keep macOS awake while it runs'
status: planning
labels:
  - epic:TASK-10153
  - owner:plan-loop
priority: high
created: 2026-12-12
moved_from: TASK-YBPRNP
---

## Description

On macOS, `chitty run` lets the Mac go to idle sleep. On 2026-12-11 a `chitty run --loop` started without `caffeinate` slept at 01:28; Docker froze until morning. The agent ran in short wake windows, saw checks time out, blocked a ticket for a false Docker fault and filed a false suggestion, and a second ticket was left in `doing`.

Change: on macOS, every `chitty run` process keeps the machine awake for its whole life by starting `caffeinate -i -w <own pid>`, which exits by itself when that process ends. Elsewhere, do nothing.

- Add to `src/chitty/run.py`:
  - pure `keep_awake_command(platform: str, pid: int) -> list[str] | None`: `["caffeinate", "-i", "-w", str(pid)]` when `platform == "darwin"`, else `None`.
  - `keep_awake() -> subprocess.Popen[bytes] | None`: starts that command for `sys.platform` and `os.getpid()` with standard streams set to `subprocess.DEVNULL` (so it never holds a caller's pipes open), at most once per process: later calls return the same process. Returns `None` off macOS.
- Call `keep_awake()` once at the top of the `run` command in `src/chitty/cli.py`, so `--loop`, `--mode plan` and single runs are all covered. Under `--loop` each child `chitty run` also holds its own; that is fine.
- A missing `caffeinate` on macOS should raise loudly (it ships at `/usr/bin/caffeinate`); do not catch it.

Out of scope: spotting "machine slept" in check output; recovering tickets stranded in `doing` after a runner dies; lid-close sleep (`-i` covers idle sleep only).

## Acceptance Criteria

- [ ] Property test `tests/test_run_keep_awake.py::test_keep_awake_command` (Hypothesis): for any positive pid and any platform string (the strategy must include `"darwin"` itself), `keep_awake_command` returns `["caffeinate", "-i", "-w", str(pid)]` exactly when the platform is `darwin`, else `None`.
- [ ] Test `tests/test_run_keep_awake.py::test_keep_awake_starts_once` runs a fresh Python subprocess (`sys.executable -c ...`, for an unused once-guard) that calls `keep_awake()` twice and reports the results. On macOS the first call returns a running process with args `["caffeinate", "-i", "-w", <that subprocess pid>]` and the second returns the same process; on other platforms both return `None`.
- [ ] Test `tests/test_run_keep_awake.py::test_run_command_keeps_awake` replaces `keep_awake` as used by `chitty.cli` with a recorder (pytest `monkeypatch`), invokes `run` through the CLI test runner in a repository with no tickets, and asserts it was called exactly once.

## Notes

### 2026-12-12T11:17:55Z plucky-zinc-wren

Suggestion origin: circuitry

### 2026-12-12T11:50:05Z plucky-zinc-wren

Re-planned on the person's request (2026-12-12): `--loop` never ends, so keeping the Mac awake for the whole run would stop it ever sleeping. Keep it awake only during each attempt.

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
