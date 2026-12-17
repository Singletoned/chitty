---
title: Suggestions to a repo-less project name are stranded
status: planning
labels:
  - epic:cross-project
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-QQXP7P
---

## Description

Two suggestions were sent with `chitty suggest mate ... --create` (from the chitty repo, 2026-12-02), creating an inbox project `mate` with an empty `repo` file in `~/.local/share/chitty/inbox/mate/`. The real repo is registered as `make-mate`. From the make-mate checkout, `chitty inbox mate` lists them, but `chitty inbox mate --pull` fails ("--pull cannot be combined with PROJECT") and so does `--dismiss` with PROJECT. There is no way to import or dismiss them from any checkout, so they were recreated by hand with `chitty add` and stay in the inbox forever.

Suggested fixes: (1) `chitty suggest --create` should warn when the name looks like an existing project (here `mate` vs `make-mate`, whose README calls the CLI `mate`); (2) allow `--pull`/`--dismiss` with PROJECT for a repo-less project, or a `chitty inbox --adopt <project>` that re-homes its suggestions into the current repo.

## Notes

### 2026-12-16T20:54:26Z golden-white-urchin

Suggestion origin: make-mate

## History

- 2026-12-16T20:54:24Z golden-white-urchin → backlog
- 2026-12-16T20:54:26Z golden-white-urchin: changed notes
- 2026-12-16T20:59:13Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:13Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QQXP7P
- 2026-12-17T12:48:09Z plan-loop: changed owner
- 2026-12-17T12:48:09Z plan-loop to-plan → planning
