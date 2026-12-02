---
title: chitty note ID - stores a literal dash instead of reading stdin
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Seen 2026-11-30: printf text | chitty note TASK-262 - appended a note reading only '-' to 8 tickets, exit 0, no warning. Only --note-file - reads stdin; the positional TEXT does not, although docs/plan/cli.md says text-option twins accept a bare - for stdin and the managed AGENTS.md block says to use - for stdin. Repairing the 8 notes took a --set-notes pass. Suggest: treat a bare - as stdin for note TEXT too (as for other text options), or refuse a note that is exactly '-'.

## Notes

### 2026-12-02T15:48:34Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:34Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:34Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:58Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:50Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:18:07Z plan-loop: changed owner
- 2026-12-02T20:18:07Z plan-loop to-plan → planning
