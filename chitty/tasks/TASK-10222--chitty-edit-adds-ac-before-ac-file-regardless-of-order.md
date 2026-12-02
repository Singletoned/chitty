---
title: "`chitty edit` adds `--ac` before `--ac-file` regardless of order"
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Running `chitty edit TASK-454 --ac-file tmp/ac1.md --ac 'make check passes.'` stored the `--ac` criterion as number 1 and the file criterion as number 2, the reverse of the command-line order. I then used `--set-ac 2` expecting to replace the second (make check) one and overwrote the main criterion instead, which cost a rebuild of the list. Criteria should be appended in command-line order across `--ac` and `--ac-file`, or the command should refuse mixing them.

## Notes

### 2026-12-02T15:48:21Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:20Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:21Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:29Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:32Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:04:26Z plan-loop: changed owner
- 2026-12-02T20:04:26Z plan-loop to-plan → planning
