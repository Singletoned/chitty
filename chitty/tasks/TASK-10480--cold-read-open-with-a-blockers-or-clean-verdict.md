---
title: 'Cold read: open with a blockers or clean verdict'
status: done
labels:
  - untestable
  - owner:human
priority: medium
created: 2026-12-12
moved_from: TASK-MMYDQS
---

## Description

### Problem

Cold reads rarely settle. The cold-read guide (`src/chitty/roles/cold-read.md`) gives readers "two equal jobs", finding blockers and finding simplifications, and asks for blockers, simplifications and properties in one report. A cheap reader almost always says something, so a planner cannot tell whether a read found anything that must be fixed, and reads again. The plan guide already says to stop at the first read with no blockers, but the report does not say clearly whether there were any.

Evidence: circuitry CIRCUIT-158 (2026-12-11) took 8 cold reads; reads 5 to 8 found only minor test details, bugs from the planner's own fixes, or a misreading.

### Change

Guide text only, in `src/chitty/roles/cold-read.md`. Make these true:

1. The report's first line is a verdict: `blockers` or `clean`. `clean` means the read found no blocker, as the guide already defines blockers; this ticket does not change that definition.
2. Simplifications and extra property ideas are suggestions: alone they do not make the verdict `blockers`, and the planner may ignore them. A weak criterion is still a blocker.
3. Finding simplifications is no longer an equal job with finding blockers; keep it as a secondary job.

Agents read this guide on every cold read, so keep it about the same length: the verdict replaces the closing "Say plainly if you found nothing serious".

Out of scope: the plan guide (`src/chitty/roles/plan.md`, TASK-10476 changes it); code that runs the read (`chitty cold-read` does not parse the report); telling readers to compare the ticket with its last read (TASK-10476 makes planners cut detail instead of adding it, which is where the new bugs came from).

## Plan

Update `src/chitty/roles/cold-read.md` only:

1. Reframe the two jobs from "two equal jobs" to main job (find real blockers, keeping the existing definition unchanged) and secondary job (find ways to simplify).
2. Open the report format with a first-line verdict (`blockers` or `clean`, where `clean` means no blockers) and allow `none` under `Blockers`.
3. Replace the closing "Say plainly if you found nothing serious." with a concise note that simplifications and extra property ideas are suggestions the planner may ignore and alone do not make the verdict `blockers`, while a weak criterion is still a blocker.
4. Keep the guide roughly the same length and run `make check` and `make test`.

## Notes

### 2026-12-14T20:59:03Z open-jade-vole

Reviewed: `src/chitty/roles/cold-read.md` now opens the report with a `blockers` or `clean` verdict, with the blocker definition unchanged (rule 1). It says simplifications and property ideas alone leave the verdict `clean`, while a weak criterion is still a blocker (rule 2), and it makes simplifying the secondary job (rule 3). The verdict replaces "Say plainly if you found nothing serious". `make check` passes, and `make test` gives 2018 passed and 767 subtests in the rebased worktree. Not blocking: `docs/plan/pipeline-and-feedback.md:101` still describes the cold read as "two equal jobs"; I sent a suggestion to update it.

## Summary

Updated `src/chitty/roles/cold-read.md` only (43 -> 45 lines, 340 -> 367 words):

- Reframed the two jobs from equal jobs to main job (find real blockers, definition unchanged) and secondary (find ways to simplify).
- Required a first-line verdict of `blockers` or `clean` (`clean` means no blockers) and allowed `none` under `Blockers`.
- Replaced the closing "Say plainly if you found nothing serious." with a note that simplifications and extra property ideas are suggestions the planner may ignore and alone leave the verdict `clean`, while a weak criterion is still a blocker.

Verified with `make check` and `make test` (1978 passed, 759 subtests passed).

## History

- 2026-12-12T11:17:59Z plucky-zinc-wren → backlog
- 2026-12-12T11:18:00Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:08Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:08Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-MMYDQS
- 2026-12-12T11:43:02Z plan-loop: changed notes
- 2026-12-12T11:48:15Z plan-loop: changed owner
- 2026-12-12T11:48:15Z plan-loop to-plan → planning
- 2026-12-12T11:49:05Z plan-loop: replaced notes; changed labels, description
- 2026-12-12T11:49:10Z plan-loop planning → cold-read
- 2026-12-12T11:49:34Z plan-loop: cold read
- 2026-12-12T11:49:35Z plan-loop cold-read → planning
- 2026-12-12T11:49:41Z plan-loop: changed description
- 2026-12-12T11:49:43Z plan-loop planning → cold-read
- 2026-12-12T11:50:01Z plan-loop: cold read
- 2026-12-12T11:50:03Z plan-loop cold-read → planning
- 2026-12-12T11:50:09Z plan-loop: changed description
- 2026-12-12T11:50:11Z plan-loop planning → cold-read
- 2026-12-12T11:50:29Z plan-loop: cold read
- 2026-12-12T11:50:31Z plan-loop cold-read → planning
- 2026-12-12T11:50:35Z plan-loop planning → to-approve
- 2026-12-12T12:52:39Z human: changed owner
- 2026-12-12T12:52:39Z human to-approve → todo
- 2026-12-12T12:53:22Z honest-coral-eel: changed owner
- 2026-12-12T12:53:22Z honest-coral-eel todo → doing
- 2026-12-12T12:55:47Z honest-coral-eel: ran work with agent_commands.agy
- 2026-12-12T12:57:37Z honest-coral-eel: wrote the plan
- 2026-12-12T13:03:31Z honest-coral-eel: changed owner, summary
- 2026-12-12T13:03:31Z honest-coral-eel doing → review
- 2026-12-14T20:59:03Z open-jade-vole: changed notes
- 2026-12-14T20:59:03Z open-jade-vole review → done
