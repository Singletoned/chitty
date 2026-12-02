---
title: chitty init writes a chitty.toml that crashes taidy
status: dropped
labels:
  - bug
created: 2026-12-02
---

## Description

chitty 0.10.0 init wrote 'review_model = "..." # default for review sessions when the command has no model' into shelfpath's chitty.toml. taidy 0.1.2 (taplo) panics on that inline comment, so 'make check' failed repo-wide and every 'chitty edit -s review' was refused. Fixed in shelfpath by moving the comment onto its own line, matching the 'work_model' comment style one line above. Suggest: have init write all explanatory comments on their own lines (the work_model line already does), and consider running the configured check after init upgrades so a broken check is reported immediately.

## Notes

### 2026-12-02T15:48:27Z kind-ebony-gannet

Suggestion origin: shelfpath

## Summary

Not a Chitty bug: taidy (taplo) panics on a long TOML line with an inline comment. Reported to taidy, 2026-12-02.

## History

- 2026-12-02T15:48:26Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:27Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:41Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:35Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T18:10:17Z kind-ebony-gannet: changed summary
- 2026-12-02T18:10:17Z kind-ebony-gannet to-plan → dropped
