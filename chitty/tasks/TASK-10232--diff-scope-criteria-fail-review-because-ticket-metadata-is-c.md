---
title: Diff-scope criteria fail review because ticket metadata is committed on the branch
status: dropped
labels:
  - bug
created: 2026-12-02
---

## Description

In circuitry, CIRCUIT-101 failed review only because its criterion said git diff --stat main lists only DESIGN.md, while Chitty itself commits the ticket file (status, plan, notes) on the ticket branch. CIRCUIT-113, CIRCUIT-132 and CIRCUIT-114 carry the same literal 'only these files change' wording and will hit the same failure. Suggested fix: have the plan guide/cold reader phrase file-scope criteria as 'apart from chitty/ ticket files', or have the review guide state that chitty/ metadata is always excluded from file-scope criteria.

## Notes

### 2026-12-02T15:48:26Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Dropped by the person, 2026-12-04: one badly worded criterion in one repository. A criterion such as "no code changes outside `DESIGN.md`" already works.

## History

- 2026-12-02T15:48:25Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:26Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:38Z kind-ebony-gannet: changed labels
- 2026-12-04T20:02:27Z kind-ebony-gannet: changed summary
- 2026-12-04T20:02:27Z kind-ebony-gannet backlog → dropped
