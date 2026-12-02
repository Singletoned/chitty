---
title: Stop a `dropped` `blocks-release` ticket blocking a release
status: done
labels:
  - epic:TASK-70
depends_on:
  - TASK-599
created: 2026-12-02
moved_from: TASK-HZ47PG
---

## Description

`make release` refuses while any ticket labelled `blocks-release` is not `done`. `release_blockers` in `scripts/release_version.py` checks `status != "done"`, so a dropped (`TASK-599`) `blocks-release` ticket blocks every release, and `TASK-654` refuses archiving it. `scripts/release.sh` has no check of its own; it runs this script.

Decision (planner, 2026-12-02): a dropped ticket will not be built, so it cannot block a release. Make `release_blockers` skip tickets whose status is `done` or `dropped`, and change the release bullet in `AGENTS.md` to say "is not `done` or `dropped`". Leave `minor_tickets` alone: it counts only `done`, and a dropped `needs-minor` ticket changed nothing users must notice.

Out of scope: `scripts/release.sh` and how other code treats `dropped`.

## Acceptance Criteria

- [x] Change the oracle of `tests/test_release_version.py::ReleaseVersionTest::test_ticket_selectors_match_labels_status_and_archive_parts` (Hypothesis property; `ticket_pairs` already draws every status in `chitty.model.STATUSES`, including `dropped`) so blockers leave out `done` and `dropped`. With only the test changed it fails; with the code change it passes. The `minor_tickets` oracle stays as it is.

## Plan

Update the blocker property oracle and demonstrate its failure, then exclude dropped tickets in the selector, update release guidance, and run formatting and checks.

## Notes

### 2026-12-02T20:36:19Z plucky-fawn-kestrel

The updated selector property failed before the fix on a dropped blocks-release ticket and passed after the fix.

### 2026-12-02T20:41:48Z open-ochre-urchin

Reviewed: Selector change and release guidance match the decision; make check passes.
1: pass - The updated property passes with the fix via .venv/bin/python -m pytest -q tests/test_release_version.py::ReleaseVersionTest::test_ticket_selectors_match_labels_status_and_archive_parts. Applied only the test diff to a merge-base worktree and ran the same test with the main checkout's Python: it failed with a dropped blocks-release ticket returned instead of an empty list. The minor oracle is unchanged.

## Summary

Dropped tickets no longer block releases; minor-version selection remains unchanged. Updated release guidance and selector property. make check and make test pass.

## History

- 2026-12-02T14:47:07Z plan-loop → planning
- 2026-12-02T14:47:18Z plan-loop: changed acceptance criteria
- 2026-12-02T14:47:53Z plan-loop planning → cold-read
- 2026-12-02T14:48:44Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:48:44Z plan-loop cold-read → planning
- 2026-12-02T14:49:05Z plan-loop planning → to-approve
- 2026-12-02T14:49:10Z plan-loop: renumbered from TASK-HZ47PG
- 2026-12-02T19:59:47Z human: changed owner
- 2026-12-02T19:59:47Z human to-approve → todo
- 2026-12-02T20:31:37Z plucky-fawn-kestrel todo → doing
- 2026-12-02T20:33:54Z plucky-fawn-kestrel: wrote the plan
- 2026-12-02T20:36:19Z plucky-fawn-kestrel: changed notes, summary; ticked acceptance criteria
- 2026-12-02T20:38:18Z plucky-fawn-kestrel doing → review
- 2026-12-02T20:41:48Z open-ochre-urchin: changed notes
- 2026-12-02T20:41:48Z open-ochre-urchin review → done
