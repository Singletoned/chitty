---
title: Tell agents to leave tickets unchanged while another run holds the lock
status: done
labels:
  - guide
  - untestable
priority: medium
created: 2026-11-09
---

## Description

In Chladnify TASK-3, agents started by hand moved a ticket to `blocked` twice because another live `chitty run` held it. When those runs ended, their locks were released (TASK-200), but the `blocked` status stayed and a person had to recover the ticket.

`chitty show <ID>` already reports a held lock as a `running:` line. That line starts with `you (` when the lock belongs to the agent's own session (`_running_line` in `src/chitty/cli.py`).

Add one bullet to `src/chitty/roles/work.md` and one to `src/chitty/roles/review.md` saying, in substance: if `chitty show` has a `running:` line that is not `you`, another run holds the ticket. Change nothing (no file edits, no status change, and never `blocked` for this alone); stop and report it so the person can retry after that run ends.

Room: in `work.md`, merge this into the existing lock-file bullet ("An empty, untracked lock file you did not create...") as one bullet about locks. `review.md` grows by one short bullet; that is worth it because each wrong `blocked` costs a person a manual recovery.

Keep the existing rules for real `blocked` cases unchanged.

Out of scope: changes to locking, `chitty run`, `chitty show`, or clearing `blocked` automatically. Do not add tests that check guide wording (`AGENTS.md`).

## Plan

Apply the shorter wording requested by review to both role guides, preserve stale-lock guidance, format and run checks.

## Notes

### 2026-12-01T21:32:35Z nimble-dusky-wren

Review failed (work): Both new lock instructions can be shorter while retaining every requirement. Replace the new wording in both guides with: “If `chitty show <ID>` has a `running:` line not starting `you (`, another run holds the ticket. Make no file edits or status changes (including `blocked`); stop and report it for retry after the run ends.” Keep the existing stale lock-file sentence in the work guide.
No numbered acceptance criteria are present. The full diff preserves the genuine blocker rules and changes no locking behavior; no guide wording tests were added.

### 2026-12-01T21:44:18Z calm-fawn-zander

Review failed (work): The wording requested in the earlier review was applied, but can still be shorter while keeping every requirement. In both guides use: “If `chitty show <ID>` has a `running:` line not starting `you (`, another run holds the ticket: change no files or status (including `blocked`); stop and report it for retry after the run ends.” Keep the existing stale lock-file sentence in the work guide. There are no numbered acceptance criteria. The complete diff preserves real blocker rules and adds no wording tests or locking changes.

### 2026-12-01T21:55:34Z intrepid-umber-adder

Review failed (work): The wording from the earlier review notes was applied but can still be shorter without losing a requirement. In both guides use: “If `chitty show <ID>` has a `running:` line not starting `you (`, another run holds it: change no files or status (including `blocked`); stop and report it for retry after the run ends.” Preserve the stale-lock sentence.
There are no numbered acceptance criteria. The complete diff preserves genuine blocker rules and adds no wording tests or locking changes.

Escalated to human review: failed review 3 times. A human should decide how to proceed, then unblock it.

### 2026-12-02T11:18:06Z human

Unblocked: three reviews each asked for slightly shorter wording. The review guide now asks for shorter wording only once per ticket (eb2790a9e); the current wording is acceptable, so review only for real defects.

### 2026-12-02T11:31:20Z friendly-yellow-yellowhammer

Reviewed: No numbered acceptance criteria. The complete diff adds the held-lock instruction to both role guides, preserves stale-lock and genuine blocker guidance, and changes no locking behavior or wording tests. The prior shortening requests are superseded by the human's acceptance. `make check` passed: 1563 tests and 859 subtests.

## History

- 2026-11-09T12:03:08Z eager-puffin → backlog
- 2026-11-09T12:03:10Z eager-puffin: changed notes
- 2026-11-09T12:04:58Z eager-puffin: changed owner, notes
- 2026-11-09T12:07:36Z eager-puffin: changed title, priority, owner, parent, description, acceptance criteria, notes
- 2026-11-11T10:18:05Z vivid-yellowhammer: changed parent
- 2026-11-30T20:31:41Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:10:55Z sunny-bronze-yellowhammer: changed notes
- 2026-12-01T16:39:59Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:48:43Z plan-loop: changed owner
- 2026-12-01T16:48:43Z plan-loop to-plan → planning
- 2026-12-01T16:49:10Z plan-loop planning → to-approve
- 2026-12-01T16:49:21Z plan-loop: replaced notes; changed labels, owner, description, acceptance criteria
- 2026-12-01T20:03:56Z human: changed owner
- 2026-12-01T20:03:56Z human to-approve → todo
- 2026-12-01T21:21:57Z youthful-white-ibis todo → doing
- 2026-12-01T21:24:10Z youthful-white-ibis: wrote the plan
- 2026-12-01T21:26:43Z youthful-white-ibis: changed summary
- 2026-12-01T21:28:59Z youthful-white-ibis doing → review
- 2026-12-01T21:32:35Z nimble-dusky-wren: changed notes
- 2026-12-01T21:32:35Z nimble-dusky-wren review → doing
- 2026-12-01T21:35:56Z calm-zinc-adder: wrote the plan
- 2026-12-01T21:38:29Z calm-zinc-adder: changed summary
- 2026-12-01T21:40:40Z calm-zinc-adder doing → review
- 2026-12-01T21:44:18Z calm-fawn-zander: changed notes
- 2026-12-01T21:44:18Z calm-fawn-zander review → doing
- 2026-12-01T21:47:40Z calm-ebony-adder: wrote the plan
- 2026-12-01T21:49:58Z calm-ebony-adder: changed summary
- 2026-12-01T21:52:03Z calm-ebony-adder doing → review
- 2026-12-01T21:55:34Z intrepid-umber-adder: changed owner, notes, summary
- 2026-12-01T21:55:34Z intrepid-umber-adder review → blocked
- 2026-12-02T11:18:06Z human: changed owner, notes
- 2026-12-02T11:18:06Z human blocked → review
- 2026-12-02T11:31:20Z friendly-yellow-yellowhammer: changed notes, summary
- 2026-12-02T11:31:20Z friendly-yellow-yellowhammer review → done
