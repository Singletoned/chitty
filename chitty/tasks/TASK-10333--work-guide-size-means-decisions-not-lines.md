---
title: 'Work guide: size means decisions, not lines'
status: done
created: 2026-12-04
---

## Description

Workers sent `TASK-10195` (49 test files from `TestCase` classes to pytest functions, about 5,700 lines) and `TASK-498` (11 files, about 1,400 lines) back to `to-plan` as "too large for one session", several times. Each was mechanical: one session later finished `TASK-10195` in about 10 minutes, mostly scripted, and a Claude worker finished `TASK-498` with no plan changes. Each bounce cost a worker run, a planning round and a human approval.

In `src/chitty/roles/work.md`, under "Return to `-s to-plan` only for real blockers", replace "or a ticket clearly too large for one session (propose a split)" with wording to this effect: "or a ticket needing more independent decisions than one session can make (propose a split). Many files with the same mechanical change are not too large: script the change or work through it in batches, committing as you go."

The guide grows by about one line. That is worth it because the bounce has happened repeatedly and costs a human approval each time. Keep the wording general: no repository, language or tool names.

## Plan

Update the size-blocker wording in src/chitty/roles/work.md so size refers to independent decisions rather than mechanical multi-file edits.

## Notes

### 2026-12-07T09:10:28Z upbeat-indigo-zander

Reviewed: The guide uses independent decisions as the size blocker, recommends scripting or batches with commits for mechanical changes, and stays general. No numbered criteria or required tests. `make check` passed.

## Summary

Updated src/chitty/roles/work.md so too-large blockers refer to independent decisions rather than mechanical multi-file changes.

## History

- 2026-12-04T20:05:29Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:29Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:18Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:07:49Z sunny-fawn-kestrel: changed title, labels, owner, description
- 2026-12-04T21:07:51Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:07:51Z sunny-fawn-kestrel planning → todo
- 2026-12-06T21:55:27Z youthful-umber-vole: changed owner
- 2026-12-06T21:55:27Z youthful-umber-vole todo → doing
- 2026-12-06T21:56:04Z youthful-umber-vole: wrote the plan
- 2026-12-06T21:59:23Z youthful-umber-vole: changed owner, summary
- 2026-12-06T21:59:23Z youthful-umber-vole doing → review
- 2026-12-07T08:48:01Z human: changed labels
- 2026-12-07T09:10:28Z upbeat-indigo-zander: changed notes
- 2026-12-07T09:10:28Z upbeat-indigo-zander review → done
