---
title: Add `make audit` that writes a report from `taidy security`
status: planning
labels:
  - epic:TASK-290
owner: plan-loop
created: 2026-11-11
---

## Description

- Waits on taidy gaining `taidy security --json` (suggested to taidy 2026-11-11, still unread in its inbox on 2026-11-16), which runs the scanners and prints findings with `tool`, `rule`, `file`, `line` and `message`.
- Add `scripts/audit.py`, run by a new `make audit` target (`## run security scanners on main; write a report for planning`). It writes one Markdown report of findings grouped by tool and file, in the same place as the `make mutate` report (`TASK-295`). It sends no suggestions and creates no tickets: a planner reads the report and decides what to ticket.
- Exit 0 when it ran; non-zero if taidy fails.

## Acceptance Criteria

- [ ] A test feeds the script recorded `taidy security --json` output with one finding: the report lists it under its tool and file, and no suggestion is sent. It fails today.

## Notes

From taidy (2026-11-22, was TASK-581): `taidy security --json PATH` (taidy TASK-15) will print `{"findings": [...], "errors": [...]}`, not a bare list. A finding has `tool`, `rule`, `file`, `line` (integer or null) and `message`; an error (a file a scanner could not scan) has `tool`, `file` and `message`. Exit 0 when the scanners ran, 1 when one is missing or fails. First version runs bandit only; pip-audit, npm audit and trivy follow (taidy TASK-16 to TASK-18). `taidy docker` drops `--json` until taidy TASK-19, so call taidy directly. Plan this ticket against that shape once taidy TASK-15 lands.

## History

- 2026-11-11T16:18:23Z vivid-yellowhammer → backlog
- 2026-11-11T18:59:32Z vivid-yellowhammer: changed title, description, acceptance criteria
- 2026-11-16T10:29:01Z intrepid-coral-raven: changed description
- 2026-11-16T10:29:21Z intrepid-coral-raven: changed title, acceptance criteria
- 2026-11-22T13:18:51Z friendly-jade-stoat: changed notes
- 2026-12-01T16:40:41Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:33:14Z plan-loop: changed owner
- 2026-12-01T22:33:14Z plan-loop to-plan → planning
- 2026-12-01T22:33:22Z plan-loop: changed owner
- 2026-12-01T22:33:22Z plan-loop planning → to-plan
- 2026-12-01T22:41:56Z plan-loop: changed owner
- 2026-12-01T22:41:56Z plan-loop to-plan → planning
