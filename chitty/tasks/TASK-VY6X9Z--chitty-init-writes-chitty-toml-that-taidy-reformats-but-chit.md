---
title: chitty init writes chitty.toml that taidy reformats, but chitty land refuses branches that touch it
status: dropped
created: 2026-12-09
provisional: true
---

## Description

In circuitry on 2026-12-09, mate format (taidy) rewrote chitty.toml written by the recent 'chitty: upgrade repository setup' commits: two spaces before inline comments instead of aligned comments, and removed a double blank line. A hotfix branch carrying that formatter output was refused by chitty land ('only chitty init on the main checkout may change it'), so the change had to be dropped by hand, and every mate format / mate check reformats it again. Suggested fix: have chitty init write chitty.toml in taidy/taplo-stable form (single blank lines, two spaces before inline comments), or have chitty land ignore whitespace-only changes to it.

## Notes

### 2026-12-09T21:08:16Z quick-white-gannet

Suggestion origin: circuitry

## Summary

Duplicate of TASK-10448 (formatter-stable chitty.toml from chitty init).

## History

- 2026-12-09T21:08:15Z quick-white-gannet → backlog
- 2026-12-09T21:08:16Z quick-white-gannet: changed notes
- 2026-12-09T21:18:25Z quick-white-gannet: changed summary
- 2026-12-09T21:18:25Z quick-white-gannet backlog → dropped
