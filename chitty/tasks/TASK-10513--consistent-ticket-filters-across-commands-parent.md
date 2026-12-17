---
title: Consistent ticket filters across commands (parent)
status: planning
labels:
  - parent
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-J9SXCK
---

## Description

The person wants one filter vocabulary wherever Chitty selects tickets (decided 2026-12-17):

- `@name` works wherever an owner is given (`--owner @human` as well as `--owner human`), and `+name` wherever a label is given (`#name` needs quoting, because an unquoted `#` starts a shell comment).
- Label and owner filters exist on every command that picks or lists tickets, not only `chitty list`. Today `chitty next` and `chitty run` take `--owner` but no label, and the MCP `next` tool takes only `owner`.
- `--needs-human` is probably obsolete once `--owner human` means "waiting on the person" (see `TASK-10512`).

Findings (2026-12-17):

- `chitty list --owner @human` silently returns no tickets, while `chitty list -l @human` works.
- In bash and in the person's zsh, an unquoted `#bug` starts a shell comment: `chitty list #bug` silently runs `chitty list`. So `#name` only works quoted or as an option value.

Child tickets carry `epic:TASK-10513`.

## Notes

### 2026-12-16T20:54:36Z golden-white-urchin

Suggestion origin: chitty

## History

- 2026-12-16T20:54:34Z golden-white-urchin → backlog
- 2026-12-16T20:54:36Z golden-white-urchin: changed notes
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-J9SXCK
- 2026-12-17T10:16:51Z golden-white-urchin: changed title, labels, priority, description
- 2026-12-17T10:16:51Z golden-white-urchin backlog → to-plan
- 2026-12-17T10:45:42Z golden-white-urchin: changed description
- 2026-12-17T11:42:01Z plan-loop: changed owner
- 2026-12-17T11:42:01Z plan-loop to-plan → planning
