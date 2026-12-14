---
title: 'Plan guide: specify outcomes, not implementation'
status: done
labels:
  - untestable
  - owner:human
priority: medium
created: 2026-12-12
moved_from: TASK-B6GTAJ
---

## Description

### Problem

Planners over-specify tickets. Each implementation detail is one more thing that can be wrong and one more thing every cold read checks. Fixing reader findings by adding more detail creates new findings, so the reads never settle.

Evidence: circuitry CIRCUIT-158 (2026-12-11) took 8 cold reads. About half its text was detail a worker would settle from the code in minutes: new function names and placement, who sorts, how dates display, test class names, data generation and patches, and the exact `chitty edit -s blocked` command (which `chitty guide work` already teaches). That detail caused 5 of the 8 reads, and reads 6 and 7 found bugs that the planner's fixes for the previous read had introduced.

### Change

Guide text only, in `src/chitty/roles/plan.md`. Make these rules true:

1. A ticket specifies what other code or people depend on (interfaces, file formats, command output, the person's experience, existing files and callers affected) and decisions with real alternatives. It leaves new function names and placement, internal data flow, test recipes (data generation, fixtures, patches) and workflow steps another Chitty guide teaches to the worker. Criteria say what a test must show and name the test, so review can run it.
2. To fix a reader finding, first try removing or loosening detail. Add detail only for a real gap.
3. After two reads in a row that found blockers, cut or split the ticket before a third read. Today the guide only says the ticket is "likely too big".
4. A command named in a ticket was checked against its help, including the options it requires.

The bullet "Where logic can be a pure function, name it as an internal surface" conflicts with rule 1: keep the advice to make such logic a pure function that tests call directly, but leave its name to the worker.

Agents read this guide every session, so keep it roughly the same length. Fold the rules into existing bullets rather than adding new ones: rule 1 absorbs "leaving generator recipes and fixture wiring to the worker" from the property-test bullet; rule 2 replaces the "Resolve reader findings" sentence; rule 3 replaces the "likely too big" sentence; rule 4 joins "Check every claim about code, commands…".

Out of scope: `src/chitty/roles/cold-read.md` (reader verdicts and flagging over-specification are TASK-10480) and tidying up after a design change (TASK-10487).

## Acceptance Criteria

- [x] `make check` and `make test` pass.

## Plan

Update `src/chitty/roles/plan.md` by folding the four rules and pure-function adjustment into existing bullets, keeping the guide roughly the same length:

1. Fold rule 1 (what a ticket specifies vs leaves to the worker) into the "One outcome, 1–3 executable criteria..." sub-bullet, absorb "leaving generator recipes and fixture wiring to the worker" from the property-test bullet, and update the criterion bullet so criteria state what each test must show and name it for workers and review.
2. Replace the "Resolve reader findings..." sentence with rule 2 (first try removing or loosening detail; add detail only for a real gap).
3. Replace the "likely too big" sentence with rule 3 (after two reads in a row that found blockers, cut or split the ticket before a third read).
4. Extend the "Check every claim..." bullet with rule 4 (check named commands and their required options against their help).
5. Update the pure-function bullet to ask for a pure function tests can call directly while leaving its name to the worker.

Verify with `make check` and `make test`.

## Notes

### 2026-12-14T20:59:02Z open-jade-vole

Reviewed: all four rules and the pure-function change are folded into existing bullets in `src/chitty/roles/plan.md` (rule 1 in the "One outcome" sub-bullet and the criterion bullet, with the generator clause taken out of the property-test bullet; rule 2 replaces "Resolve reader findings"; rule 3 replaces "likely too big"; rule 4 joins the claim-checking bullet). The guide stays roughly the same length (855 to 895 words).
1: pass - `make check` (ruff, pyright: 0 errors) and `make test` (2018 passed, 767 subtests) in the rebased worktree.

## Summary

Updated `src/chitty/roles/plan.md` (82 lines / 855 words -> 85 lines / 895 words) by folding all four rules and the pure-function adjustment into existing bullets:

- Rule 1: specified external/person-facing contracts and decisions with real alternatives while leaving new function names/placement, internal data flow, test recipes, and steps taught by other Chitty guides to the worker; absorbed the generator/fixture clause from the property-test bullet; updated the criterion bullet so criteria state what each test must show and name it for workers and review.
- Rule 2: replaced the reader-findings resolution sentence so planners first try removing or loosening detail and add detail only for a real gap.
- Rule 3: replaced the "likely too big" sentence with cutting or splitting the ticket before a third read after two reads in a row find blockers.
- Rule 4: extended the claim-checking bullet to check named commands and their required options against their help.
- Pure-function bullet: kept requiring a pure function tests can call directly, leaving its name to the worker.

Verified with `make check` (ruff format, ruff check, pyright passed) and `make test` (1999 passed, 759 subtests passed).

## History

- 2026-12-12T11:17:59Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:59Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:19Z plucky-zinc-wren: changed title, labels, priority, notes
- 2026-12-12T11:20:19Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-B6GTAJ
- 2026-12-12T11:41:15Z plan-loop: changed owner
- 2026-12-12T11:41:15Z plan-loop to-plan → planning
- 2026-12-12T11:42:02Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T11:42:03Z plan-loop planning → cold-read
- 2026-12-12T11:42:24Z plan-loop: cold read
- 2026-12-12T11:42:24Z plan-loop cold-read → planning
- 2026-12-12T11:42:35Z plan-loop: changed description
- 2026-12-12T11:42:37Z plan-loop planning → cold-read
- 2026-12-12T11:42:54Z plan-loop: cold read
- 2026-12-12T11:42:56Z plan-loop cold-read → planning
- 2026-12-12T11:43:04Z plan-loop planning → to-approve
- 2026-12-14T11:57:46Z human: changed owner
- 2026-12-14T11:57:46Z human to-approve → todo
- 2026-12-14T12:05:37Z youthful-fawn-toad: changed owner
- 2026-12-14T12:05:37Z youthful-fawn-toad todo → doing
- 2026-12-14T12:06:52Z youthful-fawn-toad: wrote the plan
- 2026-12-14T12:13:48Z youthful-fawn-toad: changed owner, summary
- 2026-12-14T12:13:48Z youthful-fawn-toad doing → review
- 2026-12-14T20:59:02Z open-jade-vole: changed notes; ticked acceptance criteria
- 2026-12-14T20:59:02Z open-jade-vole review → done
