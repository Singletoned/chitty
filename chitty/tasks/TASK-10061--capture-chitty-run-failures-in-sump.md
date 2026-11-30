---
title: Capture chitty run failures in Sump
status: backlog
labels:
  - epic:TASK-10153
created: 2026-11-27
---

## Description

Unattended `chitty run` failures (configured check failing, a ticket moving to `error`, the runner itself crashing) are currently only in `.git/chitty/run/*.log` and ticket notes, spread across checkouts. `make release` now records every failure with `sump capture chitty` (commit f0e2345f7, `scripts/report_release_failure.py`), which gives a single queue an agent can work through.

Proposal: when Sump is installed, `chitty run` calls `sump capture <project>` for each of those events, with the ticket ID, log path and the log's tail as context. Behaviour lives in the runner module, not `cli.py`. Decide whether to make it opt-in through a `chitty.toml` setting.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:48:56Z mellow-amber-wren → backlog
- 2026-11-27T08:48:57Z mellow-amber-wren: changed notes
- 2026-11-30T20:29:46Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:58Z sunny-bronze-yellowhammer: changed labels
