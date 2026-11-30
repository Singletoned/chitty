---
title: Add `chitty fetch-errors`, run before each ticket
status: backlog
labels:
  - plan-next
  - epic:TASK-10153
created: 2026-11-11
---

## Description

- `chitty fetch-errors` runs a configured command, which may check several sources (Sump, CI).
- No errors: does nothing.
- Errors: starts a worker on a stronger model than the usual workers (configured). It dedupes the errors with tools, then for each:
  - small bug (for example, a test failing for a silly reason): a bug ticket that the next `chitty run` picks up;
  - anything needing a human decision: a `backlog` ticket.
- `chitty run` calls it before choosing a ticket.
- Open: small bugs should beat every `todo` ticket, but priority tops out at `high`. Add `urgent`, or rank `bug`-labelled tickets first?

## Notes

Decided by the person, 2026-11-30: Sump may be one error source but must never be a dependency; other repositories use other trackers, such as Sentry. Error sources stay a configured command, as this description already says.

## History

- 2026-11-11T10:02:52Z jolly-heron → backlog
- 2026-11-30T20:29:51Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:39Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:35:41Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T20:41:05Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:09Z sunny-bronze-yellowhammer: replaced notes
- 2026-11-30T21:38:11Z sunny-bronze-yellowhammer: changed labels
