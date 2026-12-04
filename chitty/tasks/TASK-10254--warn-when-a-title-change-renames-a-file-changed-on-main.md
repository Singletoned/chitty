---
title: Warn when a title change renames a file changed on `main`
status: to-plan
labels:
  - bug
  - epic:TASK-376
created: 2026-12-02
---

## Description

A task file's name holds its title (`TASK-12--add-search.md`), so `chitty edit -t` renames the file (`Repo` edit path in `src/chitty/store.py`). In circuitry (`CIRCUIT-VE8XHN`, 2026-11-30), a planner retitled a ticket on a `plan/` branch after claiming it on `main`. Rebasing gave a modify/delete conflict that had to be fixed by hand.

Decided (the person, 2026-12-04): keep renaming, and warn. When `chitty edit -t` on a branch other than `main` renames a file that `main` changed since the merge base, print a warning that names the conflict risk and how to avoid it (land or rebase first).

## Notes

### 2026-12-02T15:48:36Z kind-ebony-gannet

Suggestion origin: circuitry

## History

- 2026-12-02T15:48:36Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:36Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:05Z kind-ebony-gannet: changed labels
- 2026-12-02T16:07:07Z kind-ebony-gannet: changed labels
- 2026-12-04T11:56:01Z kind-ebony-gannet: changed title, description
- 2026-12-04T11:56:01Z kind-ebony-gannet backlog → to-plan
