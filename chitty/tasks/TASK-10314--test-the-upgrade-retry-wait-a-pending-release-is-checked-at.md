---
title: 'Test the upgrade retry wait: a pending release is checked at most once a minute'
status: done
created: 2026-12-03
---

## Description

No test checks the retry wait in `_check` in `src/chitty/upgrade.py`. If `pending-release` holds a version that is not yet marked `out`, and the file's mtime is less than `UPGRADE_RETRY_SECONDS` (60) before `_now()`, `_check` returns without asking PyPI. Otherwise it touches the file and makes a request. The `data` fixture in `tests/test_upgrade.py` sets `UPGRADE_RETRY_SECONDS` to 0, so every existing test retries straight away.

Add a Hypothesis property test, `tests/test_upgrade.py::test_retry_waits_after_last_check`, using the `data` fixture. Inside the test, set `UPGRADE_RETRY_SECONDS` back to 60 with `monkeypatch`. Draw a whole number of elapsed seconds from 0 to 120 (`st.integers`). Write `0.1.31\n` to `data.pending`, set its mtime with `os.utime` to a fixed whole number such as `1_700_000_000`, and patch `upgrade._now` to return that mtime plus the elapsed seconds. Floats would make the 60-second boundary depend on rounding. Then call `upgrade.check_for_upgrade()` once. The property: a request to PyPI is made if and only if the elapsed time is at least 60 seconds. Count requests through `_PyPIHandler.requests` and reset it for each example. Set `_PyPIHandler.version = "0.1.30"` so the file never becomes `out`, because another test leaves it at `0.1.31`. Suppress the `function_scoped_fixture` health check, as `tests/test_config.py` does.

Out of scope: changing `src/chitty/upgrade.py` or the other tests.

## Acceptance Criteria

- [x] `tests/test_upgrade.py::test_retry_waits_after_last_check` passes on unchanged source, and fails when the two lines `if path.stat().st_mtime > _now() - UPGRADE_RETRY_SECONDS:` and `return` in `_check` in `src/chitty/upgrade.py` are deleted (restore them afterwards)

## Plan

Add the specified property test using the local PyPI server and fixed timestamps; verify it passes normally and fails with the retry guard temporarily removed, then restore the source, format, check and commit.

## Notes

### 2026-12-04T22:27:01Z kind-teal-jay

Reviewed:
1: pass - `.venv/bin/python -m pytest tests/test_upgrade.py::test_retry_waits_after_last_check -q` passed; in a temporary worktree with the retry guard deleted, the same test failed at elapsed 0 with `assert 1 == 0`. `make check` passed; the original source was unchanged.

## Summary

Added a property test for the pending release retry interval. The test passes on unchanged source and fails at elapsed 0 when the retry guard is removed; the source was restored. make check and tests/test_upgrade.py pass.

## History

- 2026-12-03T23:05:54Z zesty-jade-newt → to-plan
- 2026-12-04T09:34:38Z plan-loop: changed owner
- 2026-12-04T09:34:38Z plan-loop to-plan → planning
- 2026-12-04T09:35:21Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:35:21Z plan-loop planning → cold-read
- 2026-12-04T09:36:20Z plan-loop: changed title, description, acceptance criteria
- 2026-12-04T09:36:20Z plan-loop cold-read → to-approve
- 2026-12-04T19:58:32Z human: changed owner
- 2026-12-04T19:58:32Z human to-approve → todo
- 2026-12-04T22:13:50Z youthful-lilac-dormouse todo → doing
- 2026-12-04T22:15:57Z youthful-lilac-dormouse: wrote the plan
- 2026-12-04T22:16:55Z youthful-lilac-dormouse: changed summary
- 2026-12-04T22:21:05Z youthful-lilac-dormouse: changed owner
- 2026-12-04T22:21:05Z youthful-lilac-dormouse doing → review
- 2026-12-04T22:27:01Z kind-teal-jay: changed notes; ticked acceptance criteria
- 2026-12-04T22:27:01Z kind-teal-jay review → done
