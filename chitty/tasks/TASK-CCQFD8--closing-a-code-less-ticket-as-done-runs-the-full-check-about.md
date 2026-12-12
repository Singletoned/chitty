---
title: Closing a code-less ticket as done runs the full check (about 2 min each)
status: dropped
created: 2026-12-12
provisional: true
---

## Description

Seen 2026-12-11 during backlog triage in a `plan/` worktree. Closing 10 grouping (parent) tickets whose children were all done needed `chitty edit <ID> -s review` and then `-s done --summary ...` (`done` refuses without `review` first). Each `-s review` started `make check test` (child process of `chitty edit`) and took about 2 minutes, so the 10 closes took about 20 minutes. The `to-plan` moves in the same batch took about 1 second each. `-s dropped --summary` edits also queued behind them.

These tickets have no branch and no code changes; the check proves nothing about them, and the same check result for an unchanged `main` was already known.

Suggested, smallest first:
- Do not run the check when moving to `review` if the ticket has no branch, or its branch has no commits beyond `main` (nothing to check).
- Or allow `-s done --summary` straight from `backlog`/`to-plan` for tickets with no branch (closing a grouping ticket whose work shipped elsewhere), as `dropped --summary` already is.
- At least print that the check is running, so the user knows why the edit is slow.

## Notes

### 2026-12-12T11:17:55Z plucky-zinc-wren

Suggestion origin: chitty

## Summary

Merged into TASK-10478: closing a branchless ticket straight to done skips the check.

## History

- 2026-12-12T11:17:54Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:55Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:12Z plucky-zinc-wren: changed summary
- 2026-12-12T11:20:12Z plucky-zinc-wren backlog → dropped
