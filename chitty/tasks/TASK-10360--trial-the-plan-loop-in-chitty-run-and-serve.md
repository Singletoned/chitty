---
title: Trial the plan loop in `chitty run` and `serve`
status: done
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10354
  - TASK-10351
  - TASK-10358
  - TASK-10357
  - TASK-10364
created: 2026-12-05
moved_from: TASK-WDSGRM
---

## Description

Workers cannot check a real agent session or a browser, so this is the person's check of the plan loop once it lives in Chitty.

1. Add this repository's `[plan_commands]` to `chitty.toml` on `main` (the example in `docs/plan/config.md`).
2. Move waiting records once: `mv var/plan-loop/*.yaml "$(git rev-parse --git-common-dir)/chitty/plan/"`.
3. Run `chitty run --loop --mode plan` in one terminal and `chitty serve` in another.
4. On the page: approve one ticket, send one back with a note, and join one marked **Needs conversation** with `chitty join <ID>`. Check that buttons act in place without the page jumping, and that each card says the problem and the plan separately.

File what goes wrong as `epic:plan-loop` tickets.

## Acceptance Criteria

- [ ] `chitty run --loop --mode plan` plans at least two tickets that reach the page; one approved ticket reaches `todo`, one sent-back ticket is re-planned, and one session is joined with `chitty join`.

## Notes

### 2026-12-08T09:36:00Z human

Reviewed:
1: pass - plan loop has run many tickets via chitty run and serve.

## History

- 2026-12-05T08:48:32Z witty-silver-jay → planning
- 2026-12-05T08:52:51Z witty-silver-jay: changed dependencies
- 2026-12-05T08:52:54Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:56:39Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-WDSGRM
- 2026-12-05T09:37:18Z witty-silver-jay: changed dependencies
- 2026-12-05T09:58:55Z witty-silver-jay: changed priority
- 2026-12-08T09:16:36Z daring-bronze-wren: changed owner
- 2026-12-08T09:16:36Z daring-bronze-wren todo → review
- 2026-12-08T09:36:00Z human: changed owner, notes
- 2026-12-08T09:36:00Z human review → done
