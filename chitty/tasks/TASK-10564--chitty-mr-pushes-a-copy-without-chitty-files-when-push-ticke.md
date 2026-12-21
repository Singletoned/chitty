---
title: '`chitty mr` pushes a copy without chitty files when `push_tickets = false`'
status: todo
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10567
  - TASK-10568
created: 2026-12-19
moved_from: TASK-G334RP
---

## Description

Design: `docs/plan/merge-requests.md`, "Pushing ticket files". `TASK-10568` added the `push_tickets` setting; nothing reads it yet, so `chitty mr` (`src/chitty/mr.py`) always pushes Chitty's files.

With `push_tickets = false`, `chitty mr` pushes a stripped copy of the target to the same-named remote branch, still without force. The local target, ticket selection, draft and `gh` calls are unchanged.

The copy:

- `chitty mr` fetches `main_branch` from the remote. Target commits reachable from it are kept as they are. The others are rewritten in place on their own (rewritten) parents; the copy is never moved onto a newer remote `main_branch`. Upstream only receives rewritten commits, so the kept set changes only if the person rebases the target.
- Each rewritten tree drops what `chitty init` adds: `chitty/`, `chitty.toml`, the managed block in `AGENTS.md` (with the blank line before it), the `.worktrees/` line in `.gitignore`, and a `CLAUDE.md` symlink to `AGENTS.md` when `AGENTS.md` goes. A file left empty is removed.
- A commit whose stripped tree equals its rewritten parent's is dropped. Author, committer, dates and message are kept, so the same target gives the same IDs and new target commits only add commits: pushes fast-forward unless the target was rebased.
- Refused before pushing, naming the cause: the remote has no `main_branch`; a merge commit among the commits to rewrite.
- Update "Pushing ticket files" in `docs/plan/merge-requests.md` and `chitty mr` in `docs/plan/cli.md`.

Out of scope: merge commits; an upstream `.gitignore` already listing `.worktrees/`; commit messages naming tickets; signatures.

Regression tests: the existing `tests/test_mr.py`.

## Acceptance Criteria

- [ ] An integration test in `tests/test_mr.py` (bare remote, stub `gh`, as the existing tests) shows: with `push_tickets = false`, setup committed on local `main` that remote `main` lacks, and a target holding a code commit, a commit changing only ticket files and one changing code and ticket files, `chitty mr` makes the remote target the remote `main` plus exactly the two code commits, with their messages and authors and none of the items above; the local target is unchanged; a rerun leaves the remote tip the same; after a further code commit and an unrelated commit on remote `main`, a rerun succeeds and the previous remote tip is an ancestor of the new one.
- [ ] A Hypothesis property test in `tests/test_mr.py`, through the public operation or a helper: for generated linear commit sequences on a base without chitty files, each changing any mix of code files, ticket files, `chitty.toml`, the `AGENTS.md` block and `.gitignore`, rewriting twice gives the same IDs; rewriting a longer sequence extends the copy of its prefix; no rewritten commit contains chitty files; the copy keeps exactly the commits whose stripped tree differs from their stripped parent's.
- [ ] A Hypothesis property test in `tests/test_mr.py` calls a pure function stripping chitty's additions from file contents: for `AGENTS.md` text that is empty or ends in exactly one newline, is not whitespace only, and has no chitty markers or `## Chitty` heading, stripping what `chitty init` writes into it gives back the original (empty gives a removed file); the same for `.gitignore` text without `.worktrees/`.
- [ ] Tests in `tests/test_mr.py` show that with `push_tickets = false`, a remote without `main_branch` and a target with a merge commit after the base each make `chitty mr` exit non-zero naming the cause, leaving the remote unchanged and the `gh` stub uncalled.

## History

- 2026-12-19T20:52:51Z witty-umber-adder → to-plan
- 2026-12-19T20:53:02Z witty-umber-adder: changed dependencies
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-G334RP
- 2026-12-21T12:12:01Z plan-loop to-plan → planning
- 2026-12-21T12:14:00Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:14:08Z plan-loop: changed description
- 2026-12-21T12:14:11Z plan-loop planning → cold-read
- 2026-12-21T12:14:39Z plan-loop: cold read
- 2026-12-21T12:14:41Z plan-loop cold-read → planning
- 2026-12-21T12:14:59Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:15:01Z plan-loop planning → cold-read
- 2026-12-21T12:15:27Z plan-loop: cold read
- 2026-12-21T12:15:28Z plan-loop cold-read → planning
- 2026-12-21T12:15:47Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:15:48Z plan-loop planning → cold-read
- 2026-12-21T12:16:14Z plan-loop: cold read
- 2026-12-21T12:16:15Z plan-loop cold-read → planning
- 2026-12-21T12:16:33Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:16:35Z plan-loop planning → cold-read
- 2026-12-21T12:17:20Z plan-loop: cold read
- 2026-12-21T12:17:21Z plan-loop cold-read → planning
- 2026-12-21T12:17:26Z plan-loop planning → to-approve
- 2026-12-21T13:17:25Z human to-approve → todo
