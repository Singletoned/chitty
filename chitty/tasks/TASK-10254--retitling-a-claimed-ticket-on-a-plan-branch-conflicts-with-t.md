---
title: Retitling a claimed ticket on a plan branch conflicts with the claim on main
status: backlog
labels:
  - bug
  - epic:TASK-376
created: 2026-12-02
---

## Description

The planning guide says to claim a ticket with `-s planning` in the main checkout, then plan on a `plan/` branch. Retitling there (`chitty edit -t`) renames the task file because the slug comes from the title. Rebasing the plan branch onto main then gave a modify/delete conflict: main changed the old filename (status planning), the branch deleted it and added the new filename with the status still `to-plan`. I fixed it by hand (git rm the old file, sed the status, copy the history line), which breaks the no-hand-edit rule. Seen in circuitry CIRCUIT-VE8XHN on 2026-11-30. Possible fixes: keep the filename stable after creation (ID-only, or slug fixed at creation), or have `chitty edit -t` on a branch warn that it renames a file changed on main.

## Notes

### 2026-12-02T15:48:36Z kind-ebony-gannet

Suggestion origin: circuitry

## History

- 2026-12-02T15:48:36Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:36Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:05Z kind-ebony-gannet: changed labels
- 2026-12-02T16:07:07Z kind-ebony-gannet: changed labels
