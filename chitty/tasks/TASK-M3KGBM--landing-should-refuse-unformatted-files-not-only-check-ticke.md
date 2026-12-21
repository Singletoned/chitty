---
title: Landing should refuse unformatted files, not only check ticket files on write
status: dropped
created: 2026-12-21
provisional: true
---

## Description

Need: `chitty land` (and the runner's pre-land checks) should fail when the project's formatter would change any tracked file, so unformatted code, docs and ticket files cannot reach the base branch. Today `autoformat` only formats the ticket files Chitty itself writes, and `check` is whatever command the project configures.

Why: in echonomicon, the configured `check` was `make lint test` (formatting was left out because `make check` runs `format`, which rewrites files and dirties the worktree). So nothing stopped unformatted files landing. Over time 20 files on `main` drifted: README, Makefile, docs, and old ticket files written before `autoformat` existed (plus one with a stray backtick that `chitty check` then flagged). From then on, every `mate check` in every ticket worktree rewrote those 20 unrelated files; reviewers reverted them because Chitty refuses `done` in a dirty worktree, and one agent misdiagnosed it as a taidy bug. This is a general trap: any project whose formatter writes in place hits the same "check can't include format, so format is never enforced" corner.

Ideas (receiver decides):
- A built-in landing step: run `autoformat` (or a new `format` setting) over the whole tree after rebase and refuse to land if `git diff` is non-empty, naming the files. This works with formatters that have no check mode.
- Have `chitty init` / `chitty guide setup` recommend a format-verifying check, and warn when `check` contains no formatting step.
- `chitty check` could report ticket files that `autoformat` would change (catches legacy files).

Evidence: echonomicon commits "Format files the formatter had left unformatted on main" (5090a447) and "Fail chitty's checks when formatting would change a tracked file", which added `make check-format` (format, then `git diff --exit-code`) to `check` in chitty.toml as a local workaround.

## Notes

### 2026-12-21T20:41:53Z quick-zinc-ibis

Suggestion origin: echonomicon

## Summary

Covered by `format_command` (TASK-10497): it runs the formatter and commits tracked changes before the review check, so a formatter that writes in place is enforced without being in `check`. Echonomicon can set it in `chitty.toml`.

## History

- 2026-12-21T20:41:53Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:53Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:53Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:53Z quick-zinc-ibis backlog → dropped
