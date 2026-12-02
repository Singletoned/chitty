---
title: Init leaves legacy task branches breaking list
status: dropped
created: 2026-12-02
---

## Description

In Circuitry, chitty list fails on circuit-101 because that branch has legacy parent metadata and advises running chitty init in the main checkout. Running chitty init there reports already up to date, but chitty list still fails. Migrate or safely read legacy task branches, or provide actionable migration instructions that actually resolve the error.

## Notes

### 2026-12-02T15:48:15Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: duplicate of TASK-10231 (`chitty init` migration misses ticket branches), which has the fuller report.

## History

- 2026-12-02T15:48:14Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:15Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:28Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:28Z kind-ebony-gannet backlog → dropped
