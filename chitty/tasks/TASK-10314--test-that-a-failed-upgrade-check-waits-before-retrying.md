---
title: Test that a failed upgrade check waits before retrying
status: planning
owner: plan-loop
created: 2026-12-03
---

## Description

Nothing tests the retry wait in `src/chitty/upgrade.py`: a check is skipped while the file it reads is newer than `UPGRADE_RETRY_SECONDS` (60). `tests/test_upgrade.py` sets that constant to 0 for its tests, and `test_failed_request_keeps_pending_release` (formerly `test_recent_failure_is_not_retried`) only checks that the pending release survives a failed request.

Add a test that a second check within the wait makes no request and one after it does. Show that it fails when the wait is removed.

Found in the test audit of 2026-12-03. It belongs with "Fix tests that don't check what they claim" (TASK-10269), but that ticket was already being planned.

## History

- 2026-12-03T23:05:54Z zesty-jade-newt → to-plan
- 2026-12-04T09:34:38Z plan-loop: changed owner
- 2026-12-04T09:34:38Z plan-loop to-plan → planning
