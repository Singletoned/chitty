---
title: Timing reports fail on malformed historical JUnit report
status: dropped
created: 2026-12-12
provisional: true
---

## Description

Running chitty_dev.test_timings after make test fails on shared report 20261211T092830Z-check-f3b19a591-98068cec119240ef675eb93499661b9adabf60f1.xml: duplicate test ID None.None. The newly generated report works in isolation, but the historical report prevents the command from running in this checkout. Investigate how malformed reports are generated and how to repair the shared report store.

## Notes

### 2026-12-12T21:48:24Z golden-jade-jay

Suggestion origin: chitty

## Summary

Duplicate of TASK-10485 (test report scripts skip rejected reports loudly). The bad report itself was deleted on 2026-12-12.

## History

- 2026-12-12T21:48:23Z golden-jade-jay → backlog
- 2026-12-12T21:48:24Z golden-jade-jay: changed notes
- 2026-12-12T21:50:12Z golden-jade-jay: changed summary
- 2026-12-12T21:50:12Z golden-jade-jay backlog → dropped
