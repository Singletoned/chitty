---
title: Explain how to fix 'Missing plan_commands' and drop the stray actor error
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-JB3XMC
---

## Description

`chitty run --loop --mode plan` in a project without `[plan_commands]` in `chitty.toml` (shelfpath, chitty 0.12.0) printed:

```
Error: Missing plan_commands: start, resume
━━━━ stopped · exit 1 ━━━━
Error: cannot determine actor; set CHITTY_ACTOR or provide one of CLAUDE_CODE_SESSION_ID, ...
```

Problems:
1. The first error does not say where the setting lives or what it should look like. It should name `chitty.toml`, show a `[plan_commands]` example with `start`, `resume` and `join` and their placeholders (`{session}`, `{prompt}`), and say who may add it (see the next point).
2. The second error ("cannot determine actor") appears after the run has stopped and has nothing to do with the cause. It looks like a failure path (error reporting or stop bookkeeping) that needs an actor when run from a plain terminal. It sends the user after the wrong problem. Don't need an actor on the failure path, or skip that step when there is none.
3. `chitty init` could add a commented `[plan_commands]` template, just as it does for other optional keys, so the setting can be found.

Cost: the user had to hand this to an agent, which had to read chitty's own `chitty.toml` to find the format.

## Notes

### 2026-12-07T22:16:33Z kind-ochre-toad

Suggestion origin: shelfpath

### 2026-12-07T22:20:38Z kind-ochre-toad

Merged TASK-FYRX2P (echonomicon, same report). The second error, `cannot determine actor`, is TASK-10417; this ticket is the `Missing plan_commands` message, and possibly a commented `[plan_commands]` template from `chitty init`.

### 2026-12-07T22:35:50Z kind-ochre-toad

The stray `cannot determine actor` error after the loop stops belongs to `TASK-10417`; plan only the `Missing plan_commands` message and the `chitty init` template here.

## History

- 2026-12-07T22:16:33Z kind-ochre-toad → backlog
- 2026-12-07T22:16:33Z kind-ochre-toad: changed notes
- 2026-12-07T22:20:38Z kind-ochre-toad: changed notes
- 2026-12-07T22:21:17Z kind-ochre-toad backlog → to-plan
- 2026-12-07T22:22:17Z kind-ochre-toad: renumbered from TASK-JB3XMC
- 2026-12-07T22:35:50Z kind-ochre-toad: changed notes
- 2026-12-07T23:58:30Z plan-loop: changed owner
- 2026-12-07T23:58:30Z plan-loop to-plan → planning
