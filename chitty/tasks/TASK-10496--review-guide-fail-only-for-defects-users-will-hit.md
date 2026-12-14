---
title: 'Review guide: fail only for defects users will hit'
status: done
labels:
  - untestable
  - owner:human
priority: medium
created: 2026-12-12
moved_from: TASK-F6896G
---

## Description

The review guide (`src/chitty/roles/review.md`, the bullet at line 31) says "Fail only for an unmet criterion or demonstrated defect" and "File a ticket for non-blocking improvements". Nothing says how serious a defect outside the criteria must be to fail. So reviewers fail for any edge case they can show, and each round can find a new one.

Example: TASK-10472 (`chitty init` removes ignored `[contexts.*]` settings) failed review three times and went to the person. Every round met all the criteria and failed on a new rare TOML layout: an empty context table left behind, a comment moved away from the next table, and a crash on context tables mixed with other tables in `pyproject.toml`. The person accepted it as it was.

Change that bullet so that, for a demonstrated defect no criterion covers, reviewers:

- fail only when users are likely to hit it, or when it costs a lot when hit (for example losing data users wanted, or a crash in common use);
- otherwise do not fail on that defect: name it in the review note, and file a ticket with `chitty add` if it is worth fixing.

An unmet criterion still fails as today.

Keep the wording general: the guide reaches every repository that uses Chitty, so no mention of TOML, this repository, or how many repositories use Chitty. Do not add a bullet: fold this into the existing bullet, for example into its "File a ticket for non-blocking improvements" sentence, and keep it short.

Also update the matching rule in `docs/plan/pipeline-and-feedback.md` (around line 154, "fail for unmet criteria or demonstrated defects") so the design doc agrees.

Out of scope: the `defect: fail` note format at line 58, other guides, and the retro in TASK-411.

Related: TASK-411 (retro on tickets reaching a third failed review).

## Plan

1. Fold the defect-severity threshold into the existing failure bullet at `src/chitty/roles/review.md` (line 31): fail for an unmet criterion, or for a demonstrated defect outside the criteria that users will likely hit or that costs a lot (e.g. losing wanted data or crashing in common use); otherwise note it and file a ticket with `chitty add` if worth fixing, as for non-blocking improvements.
2. Update the matching rule in `docs/plan/pipeline-and-feedback.md` (around line 154) so the design doc agrees.
3. Verify with `make check` and `make test`.

## Notes

### 2026-12-14T20:59:04Z open-jade-vole

Reviewed: the severity threshold is folded into the existing bullet in `src/chitty/roles/review.md`. It fails a defect outside the criteria only when users will likely hit it or it costs a lot; otherwise the reviewer notes it and files a ticket if it is worth fixing. An unmet criterion still fails. The wording stays general, with no new bullet. `docs/plan/pipeline-and-feedback.md` (around line 154) now agrees. `make check` passes, and `make test` gives 2018 passed and 767 subtests in the rebased worktree.

## Summary

Updated `src/chitty/roles/review.md` and `docs/plan/pipeline-and-feedback.md`:

- Folded the defect-severity threshold into the existing failure bullet in `src/chitty/roles/review.md`: fail for an unmet criterion, or for a demonstrated defect outside the criteria that users will likely hit or that costs a lot (e.g. losing wanted data or crashing in common use); otherwise note it and file a ticket with `chitty add` if worth fixing, as for non-blocking improvements.
- Updated the matching review-notes rule in `docs/plan/pipeline-and-feedback.md` to agree.
- Verified with `make check` and `chitty edit -s review` (`make check test`).

## History

- 2026-12-12T21:48:22Z golden-jade-jay → backlog
- 2026-12-12T21:48:22Z golden-jade-jay: changed notes
- 2026-12-12T21:50:53Z golden-jade-jay: changed title, labels, priority, description
- 2026-12-12T21:50:53Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-F6896G
- 2026-12-12T23:06:52Z plan-loop: changed owner
- 2026-12-12T23:06:52Z plan-loop to-plan → planning
- 2026-12-12T23:07:17Z plan-loop: replaced notes; changed title, description
- 2026-12-12T23:07:21Z plan-loop planning → cold-read
- 2026-12-12T23:07:37Z plan-loop: cold read
- 2026-12-12T23:07:38Z plan-loop cold-read → planning
- 2026-12-12T23:07:50Z plan-loop: changed description
- 2026-12-12T23:07:51Z plan-loop planning → cold-read
- 2026-12-12T23:08:12Z plan-loop: cold read
- 2026-12-12T23:08:13Z plan-loop cold-read → planning
- 2026-12-12T23:08:16Z plan-loop planning → to-approve
- 2026-12-14T12:01:01Z human: changed owner
- 2026-12-14T12:01:01Z human to-approve → todo
- 2026-12-14T12:22:07Z youthful-fawn-toad: changed owner
- 2026-12-14T12:22:07Z youthful-fawn-toad todo → doing
- 2026-12-14T12:23:08Z youthful-fawn-toad: wrote the plan
- 2026-12-14T12:26:58Z youthful-fawn-toad: changed owner, summary
- 2026-12-14T12:26:58Z youthful-fawn-toad doing → review
- 2026-12-14T20:59:04Z open-jade-vole: changed notes
- 2026-12-14T20:59:04Z open-jade-vole review → done
