---
title: Investigate thorough property test failures
status: backlog
created: 2026-12-07
moved_from: TASK-XGNZGQ
---

## Description

A thorough run on TASK-10271 found five property test failures: mdformat changes YAML quoting for title containing backslash; two owner-clearing expectations disagree with check_edit on entering review or leaving doing; inbox registration strips trailing whitespace from a valid directory name; and pull-selected-ids sees suggestions left across generated examples. See thorough report 20261206T203149Z-thorough-e3fffef76-38eeb654a048d8d4248a3bfd9d946ce6d1929b00.xml and hypothesis output for examples.

## Notes

### 2026-12-07T21:40:22Z kind-ochre-toad

Suggestion origin: chitty

### 2026-12-07T22:20:33Z kind-ochre-toad

Merged TASK-10394. The latest thorough run (`.git/chitty/test-runs/20261206T210148Z-thorough-...xml`) still has 6 failures out of 2539.

## History

- 2026-12-07T21:40:21Z kind-ochre-toad → backlog
- 2026-12-07T21:40:22Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-XGNZGQ
- 2026-12-07T22:20:33Z kind-ochre-toad: changed notes
