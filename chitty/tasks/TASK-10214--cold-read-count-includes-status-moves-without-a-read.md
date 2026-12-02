---
title: Cold-read count includes status moves without a read
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Planning TASK-261: I ran two cold reads (Haiku cold-reader agent), but after moving the ticket planning -> cold-read a third time (to settle findings before to-approve, without running a reader), `chitty edit` warned "3 cold reads; simplify or split instead of another read". The count seems to be entries into `cold-read`, not actual reads, so a planner following the guide (`-s cold-read`, then `-s planning` to settle) gets a false warning. Count `chitty cold-read` runs, or document that moving to cold-read counts as a read.

## Notes

### 2026-12-02T15:48:17Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:16Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:17Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:27Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:28Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:02:27Z plan-loop: changed owner
- 2026-12-02T20:02:27Z plan-loop to-plan → planning
