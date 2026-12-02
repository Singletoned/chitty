---
title: Make agents weigh inbox suggestions before pulling them
status: backlog
labels:
  - epic:TASK-635
created: 2026-12-02
---

## Description

Seen in echonomicon on 2026-11-30. `chitty list` printed "suggestions waiting: run chitty inbox --pull", so the agent pulled both waiting suggestions straight into the backlog without reading them. Both were stale:
- "Handle blank iTunes IDs in the Podcast Index dump" was already fixed and tested by TASK-259 (`2e575752`) two days earlier.
- "Formatter rewrites unrelated Chitty tickets" did not reproduce: `mate format` on current `main` changed nothing.

The agent then had to investigate each one, drop the new tickets with summaries and land a plan branch. The owner pointed out that suggestions are not always worth accepting.

Suggested change (either or both):
1. Change the hint `chitty list` prints, and the `chitty inbox --pull` help, to: "review suggestions with `chitty inbox`; pull only those still worth doing". Ideally allow pulling a chosen suggestion by ID and dismissing the rest with a reason, instead of all-or-nothing `--pull`.
2. Add one line to `chitty guide plan`: "Before pulling inbox suggestions, check each against `main` (already fixed? reproducible? worth it?) and dismiss stale ones rather than ticketing them."

## Notes

### 2026-12-02T15:48:34Z kind-ebony-gannet

Suggestion origin: echonomicon

## History

- 2026-12-02T15:48:34Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:34Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:22Z kind-ebony-gannet: changed labels
