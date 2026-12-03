---
title: "Release-failure docs: point at `sump list chitty`, not `chitty fetch-errors`"
status: todo
labels:
  - quick-win
  - epic:TASK-10153
  - untestable
created: 2026-11-27
---

## Description

The module docstring of `scripts/report_release_failure.py` says a captured release failure can be picked up by `chitty fetch-errors` (TASK-256). That command does not exist, and TASK-256 ruled it out: it built runner triage through `error_source` instead, which this repository has not configured yet (HUMAN-17). On 2026-11-26 an agent asked why `make release` failed did not know to look in Sump and reran the checks instead.

Change:

- In `scripts/report_release_failure.py`, replace "and `chitty fetch-errors` (TASK-256) can pick it up" with a pointer to `sump list chitty`, which shows recorded errors without claiming them.
- In `AGENTS.md`, extend the release paragraph sentence that ends "records the failure with `sump capture chitty` and exits non-zero" with one short sentence: `chitty run` failures go to the same queue (`error_reporter` in `chitty.toml`), so when asked why a release or runner failed, read `sump list chitty` before rerunning anything. This adds about 25 words to a file every agent reads; it is worth it because rerunning a release check costs minutes and the failure is already recorded.

`scripts/watch_release.py` does not mention `fetch-errors`; leave it alone. Out of scope: building `chitty fetch-errors`, and setting `error_source` (HUMAN-17).

## History

- 2026-11-27T08:49:01Z mellow-amber-wren → backlog
- 2026-11-27T08:49:02Z mellow-amber-wren: changed notes
- 2026-11-30T20:29:49Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:29Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:00Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:17Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T09:04:53Z plan-loop: changed owner
- 2026-12-03T09:04:53Z plan-loop to-plan → planning
- 2026-12-03T09:05:24Z plan-loop: replaced notes; changed title, labels, owner, description
- 2026-12-03T09:05:24Z plan-loop planning → to-approve
- 2026-12-03T09:48:35Z human: changed owner
- 2026-12-03T09:48:35Z human to-approve → todo
