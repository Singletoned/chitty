---
title: 'Review guide: name `chitty edit` for status changes'
status: to-approve
labels:
  - untestable
priority: low
created: 2026-12-21
moved_from: TASK-PJT5JW
---

## Description

Reviewers guess `chitty update` when they need to change a ticket, get an error, and have to try again. Three reviewers did this in sessions reported on 2026-12-21. The error already says to use `chitty edit`, so each guess costs one failed command.

The cause is `src/chitty/roles/review.md`. It gives options such as `-s done`, `-s doing`, `--note`, `--summary` and `--uncheck`, but never names the command they belong to. The work and planning guides do name it.

Name the command once, in the opening paragraph, so a reviewer reads it before the first of those options. Reword the sentence "Use the `chitty` CLI (or MCP tools); do not hand-edit task files" rather than adding a new rule, so the guide barely grows. Do not repeat the command at each option.

Out of scope: other guides, and a `chitty update` alias. An alias would add a second name for one command to save a single retry.

## Acceptance Criteria

- [ ] The opening paragraph of `src/chitty/roles/review.md` names `chitty edit <ID>` as the command that changes a ticket's status, notes, summary and criteria, and still says that MCP tools are allowed, that task files are not edited by hand, and that `chitty --help` is the command reference.

## History

- 2026-12-21T20:41:49Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:49Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:30Z quick-zinc-ibis: changed title, labels, priority, notes
- 2026-12-21T20:47:30Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-PJT5JW
- 2026-12-22T15:51:24Z plan-loop to-plan → planning
- 2026-12-22T15:52:38Z plan-loop: replaced notes; changed description
- 2026-12-22T15:52:44Z plan-loop planning → cold-read
- 2026-12-22T15:53:01Z plan-loop: cold read
- 2026-12-22T15:53:03Z plan-loop cold-read → planning
- 2026-12-22T15:53:11Z plan-loop: changed description, acceptance criteria
- 2026-12-22T15:53:13Z plan-loop planning → cold-read
- 2026-12-22T15:53:25Z plan-loop: cold read
- 2026-12-22T15:53:26Z plan-loop cold-read → planning
- 2026-12-22T15:53:36Z plan-loop planning → to-approve
