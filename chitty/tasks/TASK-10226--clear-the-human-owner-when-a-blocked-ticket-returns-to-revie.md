---
title: Clear the human owner when a blocked ticket returns to review
status: dropped
created: 2026-12-02
---

## Description

When a reviewer blocks a ticket, Chitty sets owner: human. Moving it back with 'chitty edit -s review' keeps owner: human, so 'chitty run' skips it until someone notices and runs '--owner ""'. Seen on echonomicon TASK-266 and TASK-45 (2026-12-01), which were blocked on Docker and an unreadable cost log. Suggest: when blocked -> review/todo/doing, clear an owner that the block set (or warn). Separately, 'chitty edit' run from main refuses tickets whose latest version is on a task branch; the error says which worktree to use, but a '--worktree auto' option or doing it automatically would save a round trip.

## Notes

### 2026-12-02T15:48:23Z kind-ebony-gannet

Suggestion origin: echonomicon

## Summary

Junk: already fixed. Moving `blocked` to review, todo or doing clears an owner of `human` (`UNBLOCK_CLEAR_OWNER_STATUSES` in `src/chitty/store.py`).

## History

- 2026-12-02T15:48:22Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:23Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:01Z kind-ebony-gannet: changed summary
- 2026-12-02T15:50:01Z kind-ebony-gannet backlog → dropped
