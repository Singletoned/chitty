---
title: Tell agents to send observations with `chitty suggest --observation`
status: done
labels:
  - untestable
depends_on:
  - TASK-117
created: 2026-11-27
moved_from: TASK-JZNQWS
---

## Description

`TASK-117` adds `chitty suggest --observation`: something an agent noticed but has no fix for (a misleading doc, a slow step, a criterion it had to guess) goes to the project inbox for the next retro, and never becomes a ticket. This tells agents it exists.

In `src/chitty/guide.md`, extend the existing `chitty suggest chitty` sentence instead of adding a paragraph, so the guide grows by about one line: if you know what should change, `chitty suggest`; if you only noticed something, add `--observation`, saying what happened and what it cost; having none is normal. Keep it general (it reaches every repository using Chitty), and drop any words the merged sentence makes redundant.

`tests/fixtures/guide-runner-expected.md` is a literal snapshot of that guide (checked by `tests/test_guide_workflow_block.py`): change the same sentence there. Do not edit this repository's managed `## Chitty` block in `AGENTS.md`; it is upgraded after landing. No change to `src/chitty/roles/` or the runner prompts: every agent reads `guide.md`. `make check` passes.

## Plan

Extend the `chitty suggest` sentence in `src/chitty/guide.md` so it stays general across repositories, covers both suggestions (when you know what should change, with `chitty` for Chitty defects) and `--observation` (what happened and what it cost; having none is normal), and drops redundant words. Update the matching snapshot line in `tests/fixtures/guide-runner-expected.md`, run `make check`, and move to `review`.

## Notes

Reviewed: diff of `main...task-10083` extends only the `chitty suggest` sentence in `src/chitty/guide.md` and matches it in `tests/fixtures/guide-runner-expected.md`; `AGENTS.md`, `src/chitty/roles/`, and runner prompts are untouched, and `TASK-117` is `done`.
1: pass - keeps treating Chitty mistakes as defects and reporting without asking, covers `chitty suggest <project> "<title>" -d "<details>"` (`chitty` for Chitty) when you know what should change and `--observation` (what happened and what it cost; having none is normal) when you only noticed something, stays general across repositories, and cuts redundant words (+14 words net, ~1 line). Verified `tests/test_guide_workflow_block.py` (18 passed) and `chitty suggest ... --observation` CLI execution.

## Summary

Extended the `chitty suggest` sentence in `src/chitty/guide.md` (and updated the matching snapshot line in `tests/fixtures/guide-runner-expected.md`) to cover both suggestions (`chitty suggest <project>`, `chitty` for Chitty defects) and `--observation` (saying what happened and what it cost; having none is normal), dropping redundant phrasing. `make check` passed.

## History

- 2026-11-27T10:52:40Z mellow-umber-urchin → planning
- 2026-11-27T10:53:04Z mellow-umber-urchin: changed description
- 2026-11-27T10:53:12Z mellow-umber-urchin planning → todo
- 2026-11-27T10:55:07Z mellow-umber-urchin: renumbered from TASK-JZNQWS
- 2026-11-28T21:33:39Z quick-ebony-otter: wrote the plan
- 2026-11-28T21:33:39Z quick-ebony-otter todo → doing
- 2026-11-28T21:45:48Z quick-ebony-otter: changed summary
- 2026-11-28T21:45:48Z quick-ebony-otter doing → review
- 2026-11-29T02:41:16Z nimble-jade-raven: changed notes
- 2026-11-29T02:41:16Z nimble-jade-raven review → done
- 2026-12-07T21:37:23Z plucky-ebony-falcon: changed owner
