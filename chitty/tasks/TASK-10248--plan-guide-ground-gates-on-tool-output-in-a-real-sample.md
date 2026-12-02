---
title: "Plan guide: ground gates on tool output in a real sample"
status: dropped
created: 2026-12-02
---

## Description

echonomicon TASK-H8WQDD (ZAP scan gate) went back to planning three times. Each plan guessed what the ZAP JSON report contains. The real report then contradicted it: rule 10055 puts the flagged CSP directive in `otherinfo`, while `evidence` holds an unrelated directive, and `otherinfo` also contains a random port and script hashes. Each round cost a worker session plus a re-plan.

Suggested plan-guide line: "When a criterion gates on an external tool's output (scanner report, linter JSON, API response), get one real sample first and name the exact fields from it; do not specify matching rules from documentation alone." The guide already says to ground input contracts in sample data, but planners did not apply that to tool reports.

## Notes

### 2026-12-02T15:48:34Z kind-ebony-gannet

Suggestion origin: echonomicon

## Summary

Junk: `chitty guide plan` already says to ground input contracts in sample data; more guide text would not have changed this.

## History

- 2026-12-02T15:48:33Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:34Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:11Z kind-ebony-gannet: changed summary
- 2026-12-02T15:50:11Z kind-ebony-gannet backlog → dropped
