---
title: 'Human ticket: close when done in one step'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-JGF5Z8
---

## Description

In make-mate on 2026-12-17, closing human ticket TASK-8 (push main) after doing it took four tries: `-s done` from todo needs `-s review` first; review -> done needs a note starting `Reviewed:`; and `chitty land` in between landed the half-done state, so a second plan worktree was needed. Either allow todo -> done for `--owner human` tickets with `--human` and a note, or say the exact sequence in `chitty guide plan`.

## Notes

### 2026-12-17T20:20:59Z able-zinc-jay

Suggestion origin: make-mate

### 2026-12-17T20:22:33Z able-zinc-jay

Related: TASK-10022 lets --human close untestable tickets from todo or doing with --summary; human-owned tickets are not covered.

## History

- 2026-12-17T20:20:59Z able-zinc-jay → backlog
- 2026-12-17T20:20:59Z able-zinc-jay: changed notes
- 2026-12-17T20:22:33Z able-zinc-jay: changed title, notes
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-JGF5Z8
- 2026-12-17T20:30:45Z able-zinc-jay backlog → to-plan
- 2026-12-17T22:13:49Z plan-loop: changed owner
- 2026-12-17T22:13:49Z plan-loop to-plan → planning
