---
title: Stop subagents starting the ticket from an inherited Chitty flag
status: done
labels:
  - bug
  - epic:TASK-106
priority: high
created: 2026-11-04
---

## Description

Workers and reviewers keep seeing a subagent fail with `Agent is already processing. Specify streamingBehavior`, on `TASK-132` and `TASK-119`. Cause, found on 2026-11-04: `pi-subagent` passes unknown flags on to its child, which I confirmed by calling `parseInheritedCliArgs`, so a child of a `--chitty-review TASK-119` session gets that flag too. The extension's `session_start` handler then sends the ticket's prompt in the child, while the child's own task is starting, and that collision raises the error. It was read from the code, not reproduced end to end.

Beyond the failed subagent, a child may be handling the ticket's prompt, which costs tokens and could touch the ticket.

In `src/chitty/integrations/pi/chitty.ts`, start a ticket from either flag only when `ctx.mode === "tui"`. `ctx.hasUI` will not do: `pi-subagent` starts its child with `--mode rpc`, where it is true. Put the check around the two flag starts only, not as an early return, because `setPiSessionIdentity` and `latestState` at the top of `session_start` must still run. The `/chitty` command does not pass through this code. The Node tests build a `ctx` with no `mode`, so the flag-start tests need one added. `TASK-136` drops `pi-subagent` from `chitty run` sessions, but this still matters for an agent command that adds it back, and for `pi` started by hand.

Out of scope: changing `pi-subagent`, and whether workers should use subagents at all.

## Acceptance Criteria

- [x] `__version__` is bumped above `main`'s
- [x] A Node test shows both flags sending no prompt in `rpc` mode, with the session identity still set, and starting the ticket in `tui` mode

## Plan

1. Update the session-start guard to allow flag-driven starts only in `tui` mode, retaining identity and state setup for all modes.\\n2. Test both inherited flags in `rpc` and `tui` modes, verifying no `rpc` prompt and that session identity is still established.\\n3. Bump the version, run the focused Node tests and `make check`, then re-verify every criterion before review.

## Notes

Cold read of the split by a fresh Sonnet subagent, 2026-11-04. Fixed: my fix would have done nothing, because the child runs in `--mode rpc`, not the `--mode json` I assumed; the runner source confirms it, and `hasUI` is true there. Also the guard's placement and the existing tests.

Ready for independent review. Verified: `make check` (ruff, pyright, Python unittest, and 27 Node tests); `rpc` and `tui` coverage covers both inherited flags and identity setup.

Reviewed: both flags are ignored in RPC mode while identity setup remains active and tickets start in TUI mode; version is 0.1.26 above main 0.1.25. `npm test`, `make check`, and `chitty check` passed.

## History

- 2026-11-04T15:11:29Z mellow-newt → todo
- 2026-11-04T15:15:10Z nimble-eel todo → doing
- 2026-11-04T15:15:47Z nimble-eel: wrote the plan
- 2026-11-04T15:17:28Z mellow-newt: changed description, acceptance criteria, notes
- 2026-11-04T15:20:37Z nimble-eel: ticked acceptance criteria
- 2026-11-04T15:20:55Z nimble-eel: changed acceptance criteria; wrote the plan
- 2026-11-04T15:30:39Z nimble-eel: ticked acceptance criteria
- 2026-11-04T15:35:10Z nimble-eel: changed notes
- 2026-11-04T15:35:10Z nimble-eel doing → review
- 2026-11-04T15:39:03Z witty-adder: changed notes
- 2026-11-04T15:39:03Z witty-adder review → done
- 2026-11-05T14:44:55Z vivid-wren done → archived
