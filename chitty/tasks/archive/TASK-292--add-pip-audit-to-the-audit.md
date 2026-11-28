---
title: Add pip-audit to the audit
status: backlog
labels:
  - epic:TASK-290
depends_on:
  - TASK-291
created: 2026-11-11
---

## Description

- Add a pip-audit adapter to `scripts/audit.py`: audit the locked dependencies (`uv export` piped to `pip-audit -r`), one suggestion per vulnerable package, titled `Audit: pip-audit <package> <vulnerability ID>`.

## Acceptance Criteria

- [ ] A test with a requirements file pinning a package with a known vulnerability gets one suggestion naming the package and ID. It fails today.

## Notes

Moved to taidy, 2026-11-11: the scanners belong in `taidy security`.

## History

- 2026-11-11T16:18:24Z vivid-yellowhammer → backlog
- 2026-11-11T18:59:33Z vivid-yellowhammer: changed notes
- 2026-11-11T18:59:34Z vivid-yellowhammer backlog → archived
