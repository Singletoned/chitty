---
title: Make it clear what to do when a human asks for a ticket mid-session
status: dropped
created: 2026-12-21
provisional: true
---

## Description

Need: when a human asks an agent, in the middle of other work, to "make a ticket for X", Chitty should make the right procedure obvious at the moment the agent acts, without the agent having to know it already. The agent should be able to tell: whether to plan the ticket itself (and how: `chitty guide plan`, cold read, approval) or only capture it for planning later; what status to give it; and what to tell the human afterwards.

Why: in echonomicon on 2026-12-21 a Claude Code session was asked for five feature tickets while working on a deploy. It ran `chitty add` with full descriptions and criteria, which put them in `todo`, ready for `chitty run`. It never ran `chitty guide plan`, because nothing pointed it there: `chitty add --help` says only "Create a task in the default context with status todo", the project instructions list `chitty guide plan` for "writing or refining tickets" but the agent saw this as quick capture, not planning, and `chitty add` printed only the path. The owner had to ask whether they were planned and have them moved to `to-plan`. The agent wasn't careless: the tool gave no signal at the point of decision.

Ideas (receiver decides):
- `chitty add` prints a one-line next step that depends on the status, e.g. "Created in to-plan: run `chitty guide plan` to plan it now, or leave it for a planner".
- `chitty add --help` and the general guide name the two paths: capture (`to-plan`, short description, no criteria needed) vs plan now (follow `chitty guide plan`), and say which is the default when a human asks for a ticket in passing.
- Refuse, or ask for confirmation of, `todo` from `chitty add` when the ticket has had no cold read, naming the command to use instead.

Related: suggestion "Tickets filed outside planning should start in to-plan, not todo" (same incident), which covers the default status; this one covers making the guidance visible at the point of use.

## Notes

### 2026-12-21T20:41:46Z quick-zinc-ibis

Suggestion origin: echonomicon

## Summary

Merged into TASK-10581 (same incident): its ideas are recorded there.

## History

- 2026-12-21T20:41:46Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:46Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:57Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:57Z quick-zinc-ibis backlog → dropped
