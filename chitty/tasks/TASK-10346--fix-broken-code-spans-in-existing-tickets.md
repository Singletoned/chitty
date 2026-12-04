---
title: Fix broken code spans in existing tickets
status: todo
depends_on:
  - TASK-10347
created: 2026-12-04
moved_from: TASK-BVW9B8
---

## Description

`TASK-10347` makes `chitty check` warn about broken backticks. About 37 existing tickets (active, done and archived, including `TASK-10086`, `TASK-202`, `TASK-208` and `TASK-538`) have them, so the warnings would be noise and the follow-up that turns them into errors could not land.

For each warning, rewrite the text so it says what its author meant, usually by re-pairing the backticks around the intended code, or by putting a quoted message that itself contains backticks in double backticks or a fenced block. Use `chitty edit` (`--replace-in-description`, `--set-ac`, `--set-notes-file`, `--summary-file`), never hand edits. Change nothing else. Where the intent is unclear, keep the words and make them plain text without code spans.

This is mechanical: script the listing, then work through the tickets in batches, committing as you go.

## Acceptance Criteria

- [ ] `chitty check` run in the main checkout after landing reports no "has broken backticks" warning. No new test.

## History

- 2026-12-04T22:20:39Z sunny-fawn-kestrel → planning
- 2026-12-04T22:21:07Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T22:21:56Z sunny-fawn-kestrel cold-read → todo
- 2026-12-04T22:22:59Z sunny-fawn-kestrel: renumbered from TASK-BVW9B8
