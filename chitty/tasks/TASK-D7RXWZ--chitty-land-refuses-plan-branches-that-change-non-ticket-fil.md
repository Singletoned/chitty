---
title: chitty land refuses plan branches that change non-ticket files
status: dropped
created: 2026-12-09
provisional: true
---

## Description

In tiro (chitty 0.11.0, main_branch teams-ax-poc), a branch from `chitty worktree plan help-requests` held one commit adding code, docs and config (`docs/help-request-categories.md`, `src/tiro/help_requests.py`, ...). `chitty land` in the worktree failed with 'Error: not a ticket file: `docs/help-request-categories.md`' and also warned 're-run `chitty init`'. tiro's CLAUDE.md tells agents to use `chitty worktree plan|hotfix` for non-ticket work and `chitty land` to fast-forward main, so either land should accept non-ticket files on plan/hotfix branches, or the guidance should say to use hotfix for code. Cost: had to fast-forward by hand with `git merge --ff-only`.

## Notes

### 2026-12-09T21:08:18Z quick-white-gannet

Suggestion origin: tiro

## Summary

Fixed on main after v0.12.0: land now says plan branches land ticket files only and names chitty worktree hotfix for code.

## History

- 2026-12-09T21:08:18Z quick-white-gannet → backlog
- 2026-12-09T21:08:18Z quick-white-gannet: changed notes
- 2026-12-09T21:18:07Z quick-white-gannet: changed summary
- 2026-12-09T21:18:07Z quick-white-gannet backlog → dropped
