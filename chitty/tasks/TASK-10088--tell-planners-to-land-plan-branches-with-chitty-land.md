---
title: Tell planners to land `plan/` branches with `chitty land`
status: review
labels:
  - untestable
owner: untestable
depends_on:
  - TASK-340
created: 2026-11-27
moved_from: TASK-TPJJP5
---

## Description

Once `TASK-340` adds `chitty land`, planners should use it instead of squashing and fast-forwarding `plan/` branches by hand.

- `src/chitty/roles/plan.md`, the bullet starting "Take `to-plan` tickets": change "then `-s todo` and land." to "then `-s todo` and run `chitty land` in the plan worktree." No other text changes, so the guide does not grow.
- `src/chitty/guide.md`, the paragraph starting "Never commit your changes on `main`": after "run the checks, then fast-forward `main`", add "(`chitty land` does this for a `plan/` branch)". This is the managed block copied into each repository's `AGENTS.md`; the main checkout's `chitty init` upgrades it after landing, so do not edit `AGENTS.md` or `CLAUDE.md` on the branch.

Out of scope: `hotfix/` and `task-<n>` branches, and any other guide wording.

## Plan

Update the planning bullet in `src/chitty/roles/plan.md` and the `main` branching paragraph in `src/chitty/guide.md` to reference `chitty land` for `plan/` branches as specified, update the literal guide snapshot in `tests/fixtures/guide-runner-expected.md` and `TICKETS_TEXT_END` in `tests/test_guide_workflow_block.py`, run `make check`, and move to `review`.

## Summary

Updated `src/chitty/roles/plan.md` ("then `-s todo` and run `chitty land` in the plan worktree.") and `src/chitty/guide.md` (added "(`chitty land` does this for a `plan/` branch)" after "fast-forward `main`"), and updated the matching snapshot in `tests/fixtures/guide-runner-expected.md` plus `TICKETS_TEXT_END` in `tests/test_guide_workflow_block.py`. `make check` passed.

## History

- 2026-11-27T12:41:32Z youthful-ebony-adder → todo
- 2026-11-27T12:47:31Z youthful-ebony-adder: renumbered from TASK-TPJJP5
- 2026-11-28T21:33:55Z quick-ebony-otter: wrote the plan
- 2026-11-28T21:33:55Z quick-ebony-otter todo → doing
- 2026-11-28T21:48:31Z quick-ebony-otter: changed summary
- 2026-11-28T21:48:31Z quick-ebony-otter doing → review
