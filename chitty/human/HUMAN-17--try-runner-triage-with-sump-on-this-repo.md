---
title: Try runner triage with Sump on this repo
status: done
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

## Summary

Done 2026-12-04, trial on the 8 real pending Sump errors (not a synthetic one, at the person's request). `scripts/claim_errors.py` plus `error_source` and `triage_model = "openai-codex/gpt-6.2-sol"` (the person chose Sol) landed in `90b0b165c`. The running loop claimed all 8 at 23:10:52, ran one Sol triage session (14 calls, $0.19), which traced each error to a fix already on `main` or an existing ticket, noted 4 tickets in `8d0e98c82` (TASK-431, TASK-679, TASK-10281, TASK-567) instead of opening duplicates, and acknowledged the claim at 23:13. The next runner pass went straight to TASK-10329 at 23:13:41 with no second triage.

## History

- 2026-12-01T20:16:42Z plan-loop → to-approve
- 2026-12-01T20:22:17Z plan-loop: renumbered from HUMAN-SR9X8Z
- 2026-12-01T21:19:17Z human: changed owner
- 2026-12-01T21:19:17Z human to-approve → todo
- 2026-12-04T23:15:13Z able-yellow-puffin: changed summary
- 2026-12-04T23:15:13Z able-yellow-puffin todo → done
