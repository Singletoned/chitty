---
title: Warn when a title change renames a file changed on `main`
status: dropped
labels:
  - bug
  - epic:TASK-376
  - owner:plan-loop
created: 2026-12-02
---

## Description

A task file's name holds its title (`TASK-12--add-search.md`), so `chitty edit -t` renames the file (`Repo` edit path in `src/chitty/store.py`). In circuitry (`CIRCUIT-VE8XHN`, 2026-11-30), a planner retitled a ticket on a `plan/` branch after claiming it on `main`. Rebasing gave a modify/delete conflict that had to be fixed by hand.

Decided (the person, 2026-12-04): keep renaming, and warn. When `chitty edit -t` on a branch other than `main` renames a file that `main` changed since the merge base, print a warning that names the conflict risk and how to avoid it (land or rebase first).

## Notes

### 2026-12-02T15:48:36Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

A ticket file's name holds its title, so `chitty edit -t` renames the file.
In circuitry, a planner claimed a ticket on `main`, then retitled it on a
`plan/` branch. Rebasing gave a modify/delete conflict that someone had to
fix by hand.


As the ticket stands: keep renaming, and warn. When `chitty edit -t` renames
a file on a branch other than `main`, and `main` changed that file since the
merge base, print a warning. It names the conflict risk and how to avoid it:
land or rebase first.


Drop it (the person agreed, 2026-12-05). The ticket would add nothing worth
having:

- **The warning exists.** Since v0.10.0 (2026-11-27), every edit on a
  non-`main` branch runs `_planning_conflict_warnings` in
  `src/chitty/store.py`. It prints `… also changed on refs/heads/main …;
  merge or rebase it now and resolve any conflict`. Circuitry was on 0.10.0
  when the incident happened.
- **The conflict is an ordinary one.** Git guesses renames from file
  content. In a scratch repo, a title-only retitle after a claim on `main`
  rebased into a normal conflict inside the renamed file (`UU`), not a
  modify/delete conflict. Only a retitle that also rewrites most of the
  file, as circuitry's commit `7ff24c8` did, makes Git see a delete plus an
  add.
- **An agent is there to fix it.** A rebase conflict stops `chitty land`
  with `rebase conflicts: <files>`. The agent landing the branch resolves it
  like any code conflict, keeping `main`'s change in the new file.

## History

- 2026-12-02T15:48:36Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:36Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:05Z kind-ebony-gannet: changed labels
- 2026-12-02T16:07:07Z kind-ebony-gannet: changed labels
- 2026-12-04T11:56:01Z kind-ebony-gannet: changed title, description
- 2026-12-04T11:56:01Z kind-ebony-gannet backlog → to-plan
- 2026-12-04T12:05:08Z plan-loop: changed owner
- 2026-12-04T12:05:08Z plan-loop to-plan → planning
- 2026-12-05T23:42:21Z human: changed summary
- 2026-12-05T23:42:21Z human planning → dropped
