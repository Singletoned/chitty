---
title: Trial the planning loop on three real `to-plan` tickets
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10158
  - TASK-10155
  - TASK-10156
  - TASK-10160
  - TASK-10161
created: 2026-11-30
moved_from: HUMAN-HYSFW8
---

## Description

Workers cannot check a real Claude session, so this is the person's check of the whole loop after its tickets land: `run --loop` in one terminal, `serve` in another, approve or answer on the page, and `resume <ID>` for a ticket marked **Needs conversation**. Note the cost per ticket from the session usage, and whether the summaries were enough to approve without opening the ticket.

## Acceptance Criteria

- [x] `scripts/plan_loop.py run --loop` plans three real tickets; each reaches the review page, at least one is approved into `todo`, and one is resumed after answering or by hand. Findings are filed as `epic:plan-loop` tickets.

## Summary

The person reported the plan loop trial a success on 2026-12-04; follow-up moves it into Chitty (TASK-10157).

## History

- 2026-11-30T21:38:47Z vivid-khaki-otter → todo
- 2026-11-30T21:41:22Z vivid-khaki-otter: changed dependencies
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from HUMAN-HYSFW8
- 2026-12-04T23:03:47Z able-yellow-puffin: changed summary
- 2026-12-04T23:03:47Z able-yellow-puffin todo → done
- 2026-12-05T08:49:33Z human: changed summary; ticked acceptance criteria
