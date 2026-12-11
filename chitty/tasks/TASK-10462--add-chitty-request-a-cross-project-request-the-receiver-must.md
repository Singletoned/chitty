---
title: 'Add chitty request: a cross-project request the receiver must answer'
status: backlog
created: 2026-12-11
moved_from: TASK-ZWNK6R
---

## Description

Owner request (echonomicon, 2026-12-09): agents need something stronger than `chitty suggest` for cross-project work, maybe `chitty request`.

Case: echonomicon's ticket HUMAN-9 needs infrastructure built in another repo, `../plinth` (OpenTofu): a bucket import, IAM users and CloudFront. Echonomicon's agents should not write tickets in plinth: plinth's planner knows its own code and decisions, and its owner controls its backlog. But `chitty suggest` is fire-and-forget. It goes into an inbox with no answer, no status, and nothing the requesting ticket can depend on. So HUMAN-9 cannot "wait on" the plinth work, and nobody is told when the request is accepted, declined or done.

Suggested shape: `chitty request <project> "<title>" --for <local ticket ID> --description-file -`.
- The receiver's planner must answer each request: accept (naming the ticket or tickets that will do it), decline with a reason, or ask a question.
- The requesting ticket can depend on the request (e.g. `depends_on: plinth:REQ-<id>`), shown as waiting in `chitty list` until the receiver's tickets are done.
- Requests are input to weigh, not instructions: the receiver plans its own tickets from them and never runs them as written.
- Keep `suggest` for low-stakes ideas and observations.

## Notes

### 2026-12-11T09:39:35Z youthful-russet-wren

Suggestion origin: echonomicon

## History

- 2026-12-11T09:39:34Z youthful-russet-wren → backlog
- 2026-12-11T09:39:35Z youthful-russet-wren: changed notes
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-ZWNK6R
