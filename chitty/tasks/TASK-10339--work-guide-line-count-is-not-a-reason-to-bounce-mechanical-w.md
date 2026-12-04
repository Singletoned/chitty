---
title: "Work guide: line count is not a reason to bounce mechanical work"
status: dropped
created: 2026-12-04
---

## Description

TASK-498 (convert 11 test files, about 1400 lines, from unittest classes to pytest fixtures) went back to to-plan several times from Codex/Pi workers, whose note said it was 'too large for one session'. A Claude worker then finished it in one session with no plan changes (about 2 commits, make check green). The 'too large for one session' escape in 'chitty guide work' seems to fire on raw size when the work is repetitive. Suggest: say that many files with the same mechanical change are not 'too large', and ask the worker to make a partial commit and keep going before it proposes a split. Cost: each bounce wasted a worker run plus human attention.

## Notes

### 2026-12-04T20:05:31Z sunny-fawn-kestrel

Suggestion origin: chitty

## Summary

Duplicate of TASK-10333 (same work-guide change about ticket size).

## History

- 2026-12-04T20:05:31Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:31Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:04:08Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:04:08Z sunny-fawn-kestrel backlog → dropped
