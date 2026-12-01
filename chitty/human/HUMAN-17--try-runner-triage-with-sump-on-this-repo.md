---
title: Try runner triage with Sump on this repo
status: todo
labels:
  - epic:TASK-10153
depends_on:
  - TASK-256
created: 2026-12-01
moved_from: HUMAN-SR9X8Z
---

## Description

After TASK-256 lands, connect this repository's Sump queue to runner triage, then check it with a real run.

1. On a `hotfix/` branch, add a small script, for example `scripts/claim_errors.py`. It runs `sump claim chitty`. If `groups` is empty, it prints nothing. Otherwise it prints the groups, then a line saying to run `sump acknowledge chitty <claim_id>` once the tickets are saved.
2. In `chitty.toml`, set `error_source` to run that script, and set `triage_model` to a model stronger than `work_model`. Choosing that model is your decision. Land the branch.
3. Run `sump capture chitty --message "triage trial"`, then `chitty run`. Check four things: one triage session runs before the ticket is chosen, it files or updates a ticket, it acknowledges the claim, and the next `chitty run` starts no triage.

## History

- 2026-12-01T20:16:42Z plan-loop → to-approve
- 2026-12-01T20:22:17Z plan-loop: renumbered from HUMAN-SR9X8Z
- 2026-12-01T21:19:17Z human: changed owner
- 2026-12-01T21:19:17Z human to-approve → todo
