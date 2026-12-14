---
title: 'Review guide: fail only for defects users will hit'
status: todo
labels:
  - untestable
  - owner:agy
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
