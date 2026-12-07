---
title: Explain how to fix 'Missing plan_commands' in chitty run --mode plan
status: dropped
created: 2026-12-07
provisional: true
---

## Description

In `echonomicon`, `chitty run --loop --mode plan` printed:

```
Error: Missing plan_commands: start, resume
━━━━ stopped · exit 1 ━━━━
Error: cannot determine actor; set CHITTY_ACTOR or provide one of CLAUDE_CODE_SESSION_ID, ...
```

Problems:
1. The first error names missing keys but not where they go or what they look like. It should say to add a `[plan_commands]` table to `chitty.toml` with `start`, `resume` (and optionally `join`), which placeholders each needs (`{session}`, `{prompt}`), and show a working example (or point to `chitty guide`/docs that do).
2. A second error about `cannot determine actor` appears after the run has stopped. It is noise from a human shell and makes it look like there are two problems. Either skip the actor lookup on that path or fall back to a human actor; at minimum don't print it after the real error.
3. `chitty init` could offer default `plan_commands` when it upgrades a repo with `workflow = "runner"`, since `--mode plan` cannot work without them.

Cost: the user had to ask an agent to find a working `[plan_commands]` block by copying from the chitty repo's own `chitty.toml`.

## Notes

### 2026-12-07T22:16:32Z kind-ochre-toad

Suggestion origin: echonomicon

## Summary

Duplicate of TASK-10438.

## History

- 2026-12-07T22:16:32Z kind-ochre-toad → backlog
- 2026-12-07T22:16:32Z kind-ochre-toad: changed notes
- 2026-12-07T22:18:00Z kind-ochre-toad: changed summary
- 2026-12-07T22:18:00Z kind-ochre-toad backlog → dropped
