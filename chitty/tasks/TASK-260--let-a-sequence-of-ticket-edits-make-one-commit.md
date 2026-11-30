---
title: Let a sequence of ticket edits make one commit
status: done
created: 2026-11-11
---

## Description

- Backlog triage on 2026-11-11 cleared `parent: TASK-106` on about 60 tickets with one `chitty edit` each. Autocommit made one commit per edit, about 60 commits for one logical change.
- `chitty edit` takes one ID, so a loop is the only way to apply one change to many tickets.
- Possible fixes: a bulk command, for example `chitty edit` taking several IDs or a filter; or a way to turn autocommit off for a sequence of commands and commit once at the end.
- Related: TASK-245 (edits slow while cold reads run); fewer commits may help there too.

## Summary

Solved by advice, not a new command: edit on a `plan/` branch and run `chitty land`, which lands all its edits as one commit. The plan guide now says so (commit a272fba6b). Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-11T10:37:05Z vivid-yellowhammer → backlog
- 2026-11-30T20:35:43Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T21:38:12Z sunny-bronze-yellowhammer: replaced notes
- 2026-11-30T21:38:14Z human: changed labels, summary
- 2026-11-30T21:38:14Z human backlog → done
