---
title: Stop probes and temp repos from registering projects in the real inbox
status: dropped
created: 2026-11-27
---

## Description

`chitty suggest` lists over 100 known projects, many of them junk: `tmp-a3nxft7jox`, `tmp-mfat2d9r5z` (2026-11-25), `probe`, `probe-bare`, `p1`, `p2`, `q`, `r`, `t559repo`, `zq-probe-59297`, plus about 90 `chitty-trial-*` entries. These are directories under `~/.local/share/chitty/inbox/`. Something (tests not using `RepoTestCase`, worker trials, or agents probing by hand) registers temporary repositories in the real inbox. That makes the unknown-project error very long and the list hard to use.

Proposal: find which code path registers them (for example a test that runs `chitty init` without a temporary `XDG_DATA_HOME`), stop it, and add a way to prune inboxes whose repository no longer exists.

## Notes

Suggestion origin: chitty

## Summary

Duplicate of TASK-310 (Stop tests registering projects in the real registry); its list of junk projects is copied there as a note. Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-27T08:49:11Z mellow-amber-wren → backlog
- 2026-11-27T08:49:12Z mellow-amber-wren: changed notes
- 2026-11-30T19:13:17Z sunny-bronze-yellowhammer: changed summary
- 2026-11-30T19:13:17Z sunny-bronze-yellowhammer backlog → dropped
