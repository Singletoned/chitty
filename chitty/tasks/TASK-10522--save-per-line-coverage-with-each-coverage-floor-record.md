---
title: Save per-line coverage with each coverage-floor record
status: backlog
labels:
  - epic:TASK-10152
priority: low
created: 2026-12-16
moved_from: TASK-XFRK4T
---

## Description

When the runner stopped because main failed the coverage floor (93.36% vs 93.38% for identical src and tests), the saved record under .git/chitty/coverage/ held only totals, so finding the two varying statements took five full make test runs (~20 min) and a diff of coverage.json files. Cause was a racy test (test_atomic_recall_mark only sometimes reaches recall.write_mark's FileExistsError branch). Proposal: when coverage_floor fails, print the files and lines covered in the baseline but not now; to do that, store executed lines per file (or a compact digest plus the coverage.json path) alongside the totals in the record. Then a flaky drop names its lines in the error itself.

## Notes

### 2026-12-16T20:54:34Z golden-white-urchin

Suggestion origin: chitty

### 2026-12-17T19:03:33Z intrepid-russet-heron

Another stop on 2026-12-17 lost two covered branches on identical source and test trees, with no change in covered statements. Save and diff executed branch arcs as well as executed lines so the diagnostic works for this case.

## History

- 2026-12-16T20:54:32Z golden-white-urchin → backlog
- 2026-12-16T20:54:34Z golden-white-urchin: changed notes
- 2026-12-16T20:59:36Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-XFRK4T
- 2026-12-17T19:03:33Z intrepid-russet-heron: changed notes
