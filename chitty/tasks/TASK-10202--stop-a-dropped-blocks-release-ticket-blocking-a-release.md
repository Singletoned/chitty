---
title: Stop a `dropped` `blocks-release` ticket blocking a release
status: todo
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

- [ ] Change the oracle of `tests/test_release_version.py::ReleaseVersionTest::test_ticket_selectors_match_labels_status_and_archive_parts` (Hypothesis property; `ticket_pairs` already draws every status in `chitty.model.STATUSES`, including `dropped`) so blockers leave out `done` and `dropped`. With only the test changed it fails; with the code change it passes. The `minor_tickets` oracle stays as it is.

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
