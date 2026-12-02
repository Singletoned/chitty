---
title: Add the `triage` role guide
status: done
labels:
  - untestable
  - epic:TASK-10153
created: 2026-12-01
moved_from: TASK-TRW6BY
---

## Description

`chitty run` will start a triage session when the configured error source has new errors (TASK-256). That session needs a role guide. Add `src/chitty/roles/triage.md`, and add `triage` to `ROLE_NAMES` in `src/chitty/store.py` but not to `TICKETS_ROLE_NAMES`, so `chitty guide triage` prints it.

The guide reaches every repository that uses Chitty, so keep it general and short. It says:

- The errors that follow come from the project's error sources, and several may share one cause.
- For each cause, search with `chitty list --all --search`. If a ticket already covers it, add a note to that ticket instead of a new one.
- A small bug with a clear fix gets `chitty add -l bug` (status `todo`). Give it a regression-test criterion.
- Anything that needs a person's decision, or is large, gets a `backlog` ticket.
- Do not change code. Change only tickets, through `chitty`.
- If the error text says how to mark errors as handled, do it after the tickets are saved.

This is a new guide read only by triage sessions, so no other guide gets longer.

## Plan

Apply the latest review wording to the triage guide, format and check the project, then return it for review.

## Notes

### 2026-12-02T02:23:46Z intrepid-ebony-lapwing

Review failed (work): The untestable guide can be shorter without losing requirements. Replace its body with:

The following errors come from the project's error sources; several may share a cause.

- For each cause, search `chitty list --all --search`. Note an existing ticket instead of creating one.
- For a small bug with a clear fix, use `chitty add -l bug` for a `todo` ticket with a regression-test criterion.
- For anything large or needing a person's decision, create a `backlog` ticket.
- Do not change code; change only tickets through `chitty`.
- If the error text explains how to mark errors handled, do so after saving tickets.

1: fail - Shorten the guide as above; all requested instructions remain.
2: pass - `chitty guide triage` prints the guide; `ROLE_NAMES` includes triage and `TICKETS_ROLE_NAMES` does not.
3: pass - The complete diff changes no other guide; `make check` passed (1559 tests, 873 subtests).

### 2026-12-02T02:36:46Z jolly-silver-falcon

Review failed (work): The guide can be shorter while preserving every instruction. The earlier review requested shortening; this further concise wording retains the requirements:

Errors follow from project error sources; several may share a cause.

- For each cause, search `chitty list --all --search`. Note a covering ticket instead of creating one.
- For a small bug with a clear fix, use `chitty add -l bug` for a `todo` ticket with a regression-test criterion.
- For large issues or ones needing a person's decision, create a `backlog` ticket.
- Change only tickets through `chitty`, not code.
- If error text says how to mark errors handled, do so after saving tickets.

1: fail - Shorten the guide as above while retaining all instructions.
2: pass - `.venv/bin/chitty guide triage` prints the guide; the diff adds triage to `ROLE_NAMES`, not `TICKETS_ROLE_NAMES`.
3: pass - The complete diff changes no other guide; `make check` passed (1559 tests, 873 subtests).

### 2026-12-02T02:49:44Z lively-coral-crane

Review failed (work): The guide can be shorter while retaining the requested instructions. The earlier reviews also requested concision; their wording has been applied, but further shortening is possible:

Errors below come from project error sources; several may share a cause.

- For each cause, search `chitty list --all --search`. Note a covering ticket instead of creating one.
- For a small bug with a clear fix, use `chitty add -l bug` for a `todo` ticket with a regression-test criterion.
- For large issues or ones needing a person's decision, create a `backlog` ticket.
- Change only tickets through `chitty`, not code.
- If error text says how to mark errors handled, do so after saving tickets.

1: fail - Shorten the guide as above, preserving the requested instructions.
2: pass - `.venv/bin/chitty guide triage` prints the guide; the diff adds triage to `ROLE_NAMES`, not `TICKETS_ROLE_NAMES`.
3: pass - The complete diff changes no other guide; `make check` passed (1559 tests, 873 subtests).

Escalated to human review: failed review 3 times. A human should decide how to proceed, then unblock it.

### 2026-12-02T11:21:18Z human

Unblocked: three reviews each asked for slightly shorter wording. The review guide now asks for shorter wording only once per ticket (eb2790a9e); the current wording is acceptable, so review only for real defects.

### 2026-12-02T11:39:01Z nimble-khaki-falcon

Reviewed: The guide meets the requested instructions; the earlier wording findings are resolved and further shortening is not grounds for failure.
1: pass - The triage guide covers shared causes, search and notes, ticket routing, ticket-only changes and handling errors after saving.
2: pass - `.venv/bin/chitty guide triage` prints the guide; the diff adds `triage` to `ROLE_NAMES`, not `TICKETS_ROLE_NAMES`.
3: pass - The complete diff changes no other guide; `make check` passed (1563 tests, 871 subtests).

## Summary

Failed review 3 times: Review failed (work): The guide can be shorter while retaining the requested instructions. The earlier reviews also requested concision; their wording has been applied, but further shortening is possible:

## History

- 2026-12-01T20:17:21Z plan-loop → to-approve
- 2026-12-01T20:22:17Z plan-loop: renumbered from TASK-TRW6BY
- 2026-12-01T21:59:26Z human: changed owner
- 2026-12-01T21:59:26Z human to-approve → todo
- 2026-12-02T02:11:26Z nimble-quartz-crane todo → doing
- 2026-12-02T02:13:48Z nimble-quartz-crane: wrote the plan
- 2026-12-02T02:16:12Z nimble-quartz-crane: changed summary
- 2026-12-02T02:18:14Z nimble-quartz-crane doing → review
- 2026-12-02T02:23:46Z intrepid-ebony-lapwing: changed notes
- 2026-12-02T02:23:46Z intrepid-ebony-lapwing review → doing
- 2026-12-02T02:27:02Z brisk-yellow-badger: wrote the plan
- 2026-12-02T02:29:13Z brisk-yellow-badger: changed summary
- 2026-12-02T02:31:15Z brisk-yellow-badger doing → review
- 2026-12-02T02:36:46Z jolly-silver-falcon: changed notes
- 2026-12-02T02:36:46Z jolly-silver-falcon review → doing
- 2026-12-02T02:40:07Z jolly-teal-puffin: wrote the plan
- 2026-12-02T02:42:20Z jolly-teal-puffin: changed summary
- 2026-12-02T02:44:21Z jolly-teal-puffin doing → review
- 2026-12-02T02:49:44Z lively-coral-crane: changed owner, notes, summary
- 2026-12-02T02:49:44Z lively-coral-crane review → blocked
- 2026-12-02T11:21:18Z human: changed owner, notes
- 2026-12-02T11:21:18Z human blocked → review
- 2026-12-02T11:39:01Z nimble-khaki-falcon: changed notes
- 2026-12-02T11:39:01Z nimble-khaki-falcon review → done
