---
title: "Plan guide: start cold reads with `chitty cold-read <ID>` when configured"
status: review
labels:
  - untestable
priority: medium
owner: untestable
depends_on:
  - TASK-10079
created: 2026-11-27
moved_from: TASK-M399KJ
---

## Description

Once `chitty cold-read <ID> [DOUBTS]` exists (`TASK-10079`), planners should use it where a repository sets `cold_read_command`, rather than starting a reader by hand.

In `src/chitty/roles/plan.md`, replace the line "Start a fresh cheap-model reader with `chitty guide cold-read <ID>`, naming what you doubt." with one of about the same length, for example: "Start a fresh cheap-model reader with `chitty cold-read <ID> "<doubts>"` when `cold_read_command` is set, otherwise with `chitty guide cold-read <ID>`, naming what you doubt." It replaces a line, so the guide does not grow.

Out of scope: setting `cold_read_command` in this repository's `chitty.toml` (done in the main checkout after this lands, never on a ticket branch); the dated trial note in `AGENTS.md`.

## Plan

Replace the cold-read bullet in `src/chitty/roles/plan.md` with concise wording telling planners to run `chitty cold-read <ID> "<doubts>"` when `cold_read_command` is set and otherwise start a fresh cheap-model reader with `chitty guide cold-read <ID>` and their doubts. Run `make check` and move to `review`.

## Summary

Replaced the cold-read line in `src/chitty/roles/plan.md` to tell planners to run `chitty cold-read <ID> "<doubts>"` if `cold_read_command` is set, and otherwise start a fresh cheap-model reader with `chitty guide cold-read <ID>` and their doubts. `make check` passed.

## History

- 2026-11-27T09:36:17Z mellow-amber-wren → planning
- 2026-11-27T09:36:29Z mellow-amber-wren planning → todo
- 2026-11-27T09:37:23Z mellow-amber-wren: renumbered from TASK-M399KJ
- 2026-11-28T21:31:02Z quick-ebony-otter: wrote the plan
- 2026-11-28T21:31:02Z quick-ebony-otter todo → doing
- 2026-11-28T21:39:20Z quick-ebony-otter: changed summary
- 2026-11-28T21:39:20Z quick-ebony-otter doing → review
