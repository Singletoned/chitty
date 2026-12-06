---
title: 'Release selector test: use explicit examples'
status: done
created: 2026-12-03
moved_from: TASK-FT672F
---

## Description

`tests/test_release_version.py::test_ticket_selectors_match_labels_status_and_archive_parts` computes its expected values with a copy of the rules in `scripts/release_version.py`. It also misses broken rules: under the `check` profile it passes when `release_blockers` treats `dropped` as open, and when `minor_tickets` accepts the label `needs-minor-old`.

Replace it with a small table of explicit tickets (path, status, labels) and the result expected from each selector, under the same test name. Reuse `parsed_ticket`; delete the `ticket_pairs` strategy and imports no longer used. Each rejected ticket differs from a selected one only in the way named, so the test fails if that rule breaks. Cover:

- `release_blockers`: an open ticket is selected; `done`, `dropped`, archived, unlabelled and `blocks-release-later` tickets are not; an unarchived open ticket whose file name contains `archive` is selected.
- `minor_tickets`: a `done` ticket is selected, archived or not; open, `dropped`, unlabelled and `needs-minor-old` tickets are not.

Out of scope: `scripts/release_version.py`, and the other tests in the file. Fixed examples, not a property: the rules are a small set of cases, and a property would copy the rules again.

## Acceptance Criteria

- [x] `tests/test_release_version.py::test_ticket_selectors_match_labels_status_and_archive_parts` passes on unchanged source and fails with each of these temporary changes, made one at a time in `scripts/release_version.py`: `release_blockers` treats `dropped` as open; `release_blockers` ignores the archive check; `release_blockers` excludes any path containing the text `archive`; `release_blockers` accepts labels starting `blocks-release`; `minor_tickets` ignores status; `minor_tickets` accepts labels starting `needs-minor`

## Plan

Replace the generated selector property with explicit independent cases, then run the focused test against unchanged source and each of the six requested temporary mutations. Run formatting and checks before committing.

## Notes

### 2026-12-06T02:46:03Z honest-quartz-lapwing

Reviewed: Explicit examples cover the requested selector cases.
1: pass - Ran the focused pytest test on unchanged source (13 passed) and in a temporary copy with each of the six requested mutations individually; each run failed (one or two cases failed), confirming test strength.

## Summary

Replaced the selector property with 13 explicit examples. The focused test passes unchanged and fails for all six requested individual mutations; the release-version test file and make check pass.

## History

- 2026-12-03T23:15:53Z plan-loop → planning
- 2026-12-03T23:17:00Z plan-loop planning → cold-read
- 2026-12-03T23:18:06Z plan-loop: changed description
- 2026-12-03T23:18:06Z plan-loop cold-read → planning
- 2026-12-03T23:18:19Z plan-loop planning → to-approve
- 2026-12-03T23:18:25Z plan-loop: renumbered from TASK-FT672F
- 2026-12-05T23:59:10Z human: changed owner
- 2026-12-05T23:59:10Z human to-approve → todo
- 2026-12-06T02:28:53Z zesty-white-heron todo → doing
- 2026-12-06T02:32:15Z zesty-white-heron: wrote the plan
- 2026-12-06T02:32:59Z zesty-white-heron: changed summary
- 2026-12-06T02:40:05Z zesty-white-heron: changed owner
- 2026-12-06T02:40:05Z zesty-white-heron doing → review
- 2026-12-06T02:46:03Z honest-quartz-lapwing: changed notes; ticked acceptance criteria
- 2026-12-06T02:46:03Z honest-quartz-lapwing review → done
