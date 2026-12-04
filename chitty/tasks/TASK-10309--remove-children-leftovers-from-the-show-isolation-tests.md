---
title: Remove children leftovers from the `show` isolation tests
status: done
created: 2026-12-03
moved_from: TASK-FEAMFC
---

## Description

`tests/test_show_authoritative_children.py` is left over from the removed children feature. Its `children` assertions cannot fail. The rest tests real behaviour: `show` reads one ticket from its branch while other tickets are malformed or in conflict.

- Rename the file with `git mv` to `tests/test_show_isolation.py`.
- In `fixture`, delete the three child tickets (`TASK-10`, `TASK-3`, `HUMAN-1`).
- In `ticket`, delete the `parent` parameter and the `parent:` line it writes.
- In `check_show`, delete the two `children` assertions. In `fixture`, rename the title `branch parent` to `branch copy`, and update the two assertions that expect it.

Keep everything else, including `MISC-1`, which shows that `show` does not parse unrelated tickets, and both patches of `Repo`.

No new tests or property: this only removes fixtures and assertions, and the remaining tests cover the kept behaviour.

Out of scope: `src/chitty/`.

## Acceptance Criteria

- [x] `git ls-files --error-unmatch tests/test_show_isolation.py` succeeds, `git ls-files tests/test_show_authoritative_children.py` prints nothing, and `grep -nE 'children|parent:|branch parent|TASK-10|TASK-3|HUMAN-1' tests/test_show_isolation.py` prints nothing.
- [x] Regression tests: `.venv/bin/pytest tests/test_show_isolation.py` passes, running `test_changed_on_both_candidate` and `test_malformed_candidate`, and `make check` passes.

## Plan

Rename the isolation test file, remove obsolete child fixtures and assertions, then format and run the requested regression tests and checks.

## Notes

### 2026-12-04T01:08:44Z jolly-zinc-eel

Reviewed: The requested cleanup preserves both isolation scenarios.
1: pass - git ls-files confirms the renamed file and absence of the old file; grep found none of the obsolete strings; the complete diff retains MISC-1 and both Repo patches.
2: pass - .venv/bin/pytest -v tests/test_show_isolation.py passed both named tests and four subtests; make check passed.

## Summary

Renamed the show isolation tests and removed obsolete child fixtures and assertions while retaining both isolation scenarios. Both tests and make check pass.

## History

- 2026-12-03T20:30:21Z plan-loop → cold-read
- 2026-12-03T20:30:30Z plan-loop: changed acceptance criteria
- 2026-12-03T21:23:32Z plan-loop: changed description, acceptance criteria
- 2026-12-03T21:23:32Z plan-loop cold-read → planning
- 2026-12-03T21:23:37Z plan-loop planning → to-approve
- 2026-12-03T21:23:40Z plan-loop: renumbered from TASK-FEAMFC
- 2026-12-03T22:50:49Z human: changed owner
- 2026-12-03T22:50:49Z human to-approve → todo
- 2026-12-04T01:01:51Z zesty-lilac-kestrel todo → doing
- 2026-12-04T01:03:40Z zesty-lilac-kestrel: wrote the plan
- 2026-12-04T01:04:09Z zesty-lilac-kestrel: changed summary
- 2026-12-04T01:05:46Z zesty-lilac-kestrel doing → review
- 2026-12-04T01:08:44Z jolly-zinc-eel: changed notes; ticked acceptance criteria
- 2026-12-04T01:08:44Z jolly-zinc-eel review → done
