---
title: Clear the human owner when a blocked ticket returns to review
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

When a reviewer blocks a ticket, Chitty sets owner: human. Moving it back with 'chitty edit -s review' keeps owner: human, so 'chitty run' skips it until someone notices and runs '--owner ""'. Seen on echonomicon TASK-266 and TASK-45 (2026-12-01), which were blocked on Docker and an unreadable cost log. Suggest: when blocked -> review/todo/doing, clear an owner that the block set (or warn). Separately, 'chitty edit' run from main refuses tickets whose latest version is on a task branch; the error says which worktree to use, but a '--worktree auto' option or doing it automatically would save a round trip.

## Notes

### 2026-12-02T15:48:23Z kind-ebony-gannet

Suggestion origin: echonomicon

### 2026-12-03T19:42:29Z kind-ebony-gannet

Reopened (the person, 2026-12-03): the drop was wrong. `UNBLOCK_CLEAR_OWNER_STATUSES` in `src/chitty/store.py` omits `review`, so `blocked` → `review` keeps owner `human`.

## History

- 2026-12-02T15:48:22Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:23Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:01Z kind-ebony-gannet: changed summary
- 2026-12-02T15:50:01Z kind-ebony-gannet backlog → dropped
- 2026-12-03T19:42:29Z kind-ebony-gannet: changed labels, notes, summary
- 2026-12-03T19:42:29Z kind-ebony-gannet dropped → to-plan
- 2026-12-03T20:02:17Z plan-loop: changed owner
- 2026-12-03T20:02:17Z plan-loop to-plan → planning
