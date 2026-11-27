---
title: Tell agents to send observations with `chitty suggest --observation`
status: todo
labels:
  - untestable
owner: untestable
depends_on:
  - TASK-117
created: 2026-11-27
moved_from: TASK-JZNQWS
---

## Description

`TASK-117` adds `chitty suggest --observation`: something an agent noticed but has no fix for (a misleading doc, a slow step, a criterion it had to guess) goes to the project inbox for the next retro, and never becomes a ticket. This tells agents it exists.

In `src/chitty/guide.md`, extend the existing `chitty suggest chitty` sentence instead of adding a paragraph, so the guide grows by about one line: if you know what should change, `chitty suggest`; if you only noticed something, add `--observation`, saying what happened and what it cost; having none is normal. Keep it general (it reaches every repository using Chitty), and drop any words the merged sentence makes redundant.

`tests/fixtures/guide-runner-expected.md` is a literal snapshot of that guide (checked by `tests/test_guide_workflow_block.py`): change the same sentence there. Do not edit this repository's managed `## Chitty` block in `AGENTS.md`; it is upgraded after landing. No change to `src/chitty/roles/` or the runner prompts: every agent reads `guide.md`. `make check` passes.

## History

- 2026-11-27T10:52:40Z mellow-umber-urchin → planning
- 2026-11-27T10:53:04Z mellow-umber-urchin: changed description
- 2026-11-27T10:53:12Z mellow-umber-urchin planning → todo
- 2026-11-27T10:55:07Z mellow-umber-urchin: renumbered from TASK-JZNQWS
