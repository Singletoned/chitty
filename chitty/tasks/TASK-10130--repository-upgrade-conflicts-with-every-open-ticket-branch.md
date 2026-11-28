---
title: Repository upgrade conflicts with every open ticket branch
status: planning
created: 2026-11-28
---

## Description

`chitty upgrade` (commit 8706f428 "chitty: upgrade repository setup" in echonomicon) rewrote every ticket's frontmatter on `main`, replacing `parent: TASK-N` with `labels: [epic:TASK-N]`. Every ticket branch that had also edited its own ticket then stopped `chitty run --loop` with `Error: ticket TASK-22 changed on both task-22 and main`. Six branches were affected. Four were fixed by hand: each was rebased, and each conflict was resolved by taking the branch's version of the ticket and applying the same parent-to-labels rewrite. Two (`task-221`, `task-228`, both dropped tickets) also have code conflicts, so they still block the runner.

What would have prevented it: the upgrade could apply the same migration to the ticket file on each open ticket branch, as a commit on that branch, or the runner could normalise both sides with the current migrations before comparing them. Also, the error should say what to do next, and it should not block the whole loop for one ticket, especially a dropped one.

Separately, CLAUDE.md guidance says "use a -file option" but the actual flag is `--description-file`; `-d-file` was tried first and rejected.

## Notes

Suggestion origin: echonomicon

## History

- 2026-11-28T13:02:10Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:10Z mellow-pearl-adder: changed notes
- 2026-11-28T20:02:07Z mellow-pearl-adder backlog → planning
