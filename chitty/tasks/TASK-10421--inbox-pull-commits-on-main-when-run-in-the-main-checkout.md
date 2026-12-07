---
title: inbox --pull commits on main when run in the main checkout
status: backlog
created: 2026-12-07
moved_from: TASK-SVWCTV
---

## Description

In taidy (2026-12-04), `chitty inbox` listed 7 suggestions and said `run chitty inbox --pull to import them`. With `autocommit = true`, `--pull` commits each imported ticket on the current branch. Run in the main checkout, that means commits on `main`, which the project guidance forbids ("Never commit your changes on `main`"). Nothing in `chitty guide plan` or the inbox hint says where to pull. I had to guess, made `chitty worktree plan inbox` and pulled there; it then produced a commit `chitty: pull TASK-EC5QWZ ...` on `plan/inbox` that still needs `chitty land`.

What would have prevented it: either make `chitty inbox --pull` refuse in the main checkout with a hint (`run chitty worktree plan inbox, then pull there`), or have it create/reuse a plan worktree itself and say which. Also mention it in `chitty guide plan`.

## Notes

### 2026-12-07T21:40:20Z kind-ochre-toad

Suggestion origin: taidy

## History

- 2026-12-07T21:40:19Z kind-ochre-toad → backlog
- 2026-12-07T21:40:20Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-SVWCTV
