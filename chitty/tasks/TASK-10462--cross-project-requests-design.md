---
title: 'Cross-project requests: design'
status: to-plan
priority: high
created: 2026-12-11
moved_from: TASK-ZWNK6R
---

## Description

Projects need work from each other, and more will (2026-12-11, the person: more things will use plinth or need features from other projects). Echonomicon's `HUMAN-9` needs plinth to build a bucket import, IAM users and CloudFront. `chitty suggest` is fire-and-forget: no answer, no status, nothing a ticket can wait on. Rules to keep: the receiving project's planner writes its own tickets from a request and never runs it as written; the receiving project's owner controls its backlog.

Wanted: the receiver must answer each request (accept naming its tickets, decline with a reason, or ask a question); the requester is told; a requesting ticket can wait on a request, shown as waiting in `chitty list` until the receiver's tickets are done. Keep `chitty suggest` for low-stakes ideas.

Decision needed: where requests live.
- A: in Chitty. Extend the inbox (machine-local, `XDG_DATA_HOME/chitty/inbox`) with a request kind and a lifecycle (waiting, accepted, declined, question, done), and a `depends_on` form such as `plinth:REQ-<id>`.
- B: in sump, as the one machine-local intake for errors, bug reports, suggestions and requests. Sump already has a queue with claim and acknowledge (`sump claim`, `sump acknowledge`), and Chitty already sends runner failures there (`error_reporter`). Chitty's inbox would read from sump, and Chitty would only add the dependency and the waiting display.

Next step: the person picks A or B; then split into tickets (storage and lifecycle, the answer command, the dependency and display, the guide text).

## History

- 2026-12-11T09:39:34Z youthful-russet-wren → backlog
- 2026-12-11T09:39:35Z youthful-russet-wren: changed notes
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-ZWNK6R
- 2026-12-11T10:17:50Z youthful-russet-wren: replaced notes; changed title, priority, description
- 2026-12-11T10:18:00Z youthful-russet-wren backlog → to-plan
