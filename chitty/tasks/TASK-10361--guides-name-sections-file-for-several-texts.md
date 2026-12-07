---
title: 'Guides: name `--sections-file -` for several texts'
status: done
depends_on:
  - TASK-10362
created: 2026-12-05
moved_from: TASK-N4GW34
---

## Description

Once `--sections-file` exists (`TASK-10363`, `TASK-10362`), point agents at it. Both guides now advise one file option with `-` and a heredoc, which leads straight into the one-stdin refusal when a ticket needs a description and criteria.

- `src/chitty/guide.md` (the managed `AGENTS.md` block): reword the sentence "Pass text containing backticks or apostrophes through a file option such as `--description-file`, using `-` and a quoted heredoc (`<<'EOF'`) for stdin." so it says to use `--sections-file -` with one quoted heredoc when passing more than one text field.
- `src/chitty/roles/plan.md`: reword the matching part of the "Put paths, globs, commands..." bullet the same way.

Reword the existing sentences; add none, so the guides do not grow.

## Plan

Reword the file-option sentence in src/chitty/guide.md and src/chitty/roles/plan.md to recommend --sections-file - with one quoted heredoc for multiple text fields without increasing word count.

## Notes

### 2026-12-07T09:14:36Z calm-teal-quail

Reviewed: Guide changes meet the requested wording; make check passed.
1: pass - git diff main...HEAD shows src/chitty/guide.md recommends --sections-file - with one quoted heredoc for several fields.
2: pass - the same diff shows src/chitty/roles/plan.md makes the matching change, without adding sentences.

## Summary

Reworded the file-option sentence in src/chitty/guide.md and src/chitty/roles/plan.md to recommend --sections-file - with one quoted heredoc for multiple fields without adding words.

## History

- 2026-12-05T09:27:21Z witty-silver-jay → todo
- 2026-12-05T09:28:39Z witty-silver-jay: renumbered from TASK-N4GW34
- 2026-12-06T21:57:40Z youthful-umber-vole: changed owner
- 2026-12-06T21:57:40Z youthful-umber-vole todo → doing
- 2026-12-06T21:58:20Z youthful-umber-vole: wrote the plan
- 2026-12-06T22:01:35Z youthful-umber-vole: changed owner, summary
- 2026-12-06T22:01:35Z youthful-umber-vole doing → review
- 2026-12-07T08:48:04Z human: changed labels
- 2026-12-07T09:14:36Z calm-teal-quail: changed notes
- 2026-12-07T09:14:36Z calm-teal-quail review → done
