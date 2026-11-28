---
title: Land ticket-only changes from a branch when a ticket is archived there
status: dropped
created: 2026-11-28
---

## Description

On 2026-11-22 a worker sent `TASK-551` back to `planning` on branch `task-551`, then a planner superseded it and ran `chitty archive` there (commit `ab335b90f`). Nothing ever landed it, because there was no code to review, so `main` still showed the ticket as `todo`. On 2026-11-28 the setup upgrade (`parent:` to `epic:` label, TASK-10085) edited `main`'s copy. After that, `chitty show TASK-551` failed with "ticket `TASK-551` changed on both `task-551` and `main`", and other commands warned "children list may be incomplete". The person saw this as the ticket having failed. Fixed by hand: merged the branch in a `plan/` worktree, kept the archive plus the label, fast-forwarded `main` (`334981b91`).
What would have prevented it: (1) when a ticket on a branch is archived or superseded with no code change, land the ticket-only commits on `main` right away (or archive on `main`); (2) the setup upgrade should migrate tickets on open ticket branches as well, or skip tickets that changed on a branch; (3) the both-changed error should say how to resolve it, not just stop.
Also: `chitty suggest -d-file -` failed with "Got unexpected extra argument (-)"; the option is `--description-file`, but `AGENTS.md` says "a `-file` option", which an agent easily reads as `-d-file`.

## Notes

Suggestion origin: chitty

## Summary

Split into: `TASK-10116` (land a `task-<n>` branch that changed only ticket files), `TASK-10130` (runner rebases a ticket branch that changed on both it and `main`), and the hotfix `be672b0fe` (the "changed on both" error now says how to resolve it). The `-d-file` wording was fixed by `688d5d77e`.

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:06Z mellow-pearl-adder: changed notes
- 2026-11-28T20:06:58Z mellow-pearl-adder: changed summary
- 2026-11-28T20:06:58Z mellow-pearl-adder backlog → dropped
