---
title: Point release and runner failures at Sump, and fix the fetch-errors reference
status: planning
labels:
  - quick-win
  - epic:TASK-10153
owner: plan-loop
created: 2026-11-27
---

## Description

`scripts/watch_release.py` and `scripts/report_release_failure.py` say failures can be picked up by `chitty fetch-errors` (TASK-256), but that command does not exist in `chitty --help` (checked 2026-11-27). On 2026-11-26 an agent asked why `make release` failed did not know to look in Sump and reran the checks instead.

Proposal: either build `chitty fetch-errors`, or change those docstrings to `sump claim chitty`. Add one line to `AGENTS.md`: when a release or runner failure is reported, check Sump first (a read-only Sump command, if one is added, is better here than `claim`).

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:01Z mellow-amber-wren → backlog
- 2026-11-27T08:49:02Z mellow-amber-wren: changed notes
- 2026-11-30T20:29:49Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:29Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:00Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:17Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T09:04:53Z plan-loop: changed owner
- 2026-12-03T09:04:53Z plan-loop to-plan → planning
