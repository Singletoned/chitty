---
title: A `## Questions` section for open questions to a person (parent)
status: done
labels:
  - close-as-done
created: 2026-11-23
---

## Description

Parent for a built-in Questions section. Requested from a personal todo repository (2026-11-23) whose workflow is an agent interviewing the person: each item keeps open questions, asked in small batches later, and answers are recorded against them. Notes is append-only free text, so questions get lost there. Coding tickets need the same: planners and reviewers return tickets to `planning` with a "decision needed" note, and a structured list makes "what does this ticket need from a person?" queryable. The person agreed (2026-11-23) to build it.

Design (option 1 of the suggestion, which fits the strict schema): a `## Questions` section, a flat task list like Acceptance Criteria (`- [ ] question`), answered by ticking the item and recording the answer under it. Extra arbitrary `##` sections stay refused. Children: accept and validate the section; add and answer questions from the CLI and MCP; mark tickets with open questions in `chitty list`.

## Notes

Suggestion origin: /Users/singletoned/src/singletoned/todo

### 2026-12-12T00:20:25Z witty-amber-marten

Backlog triage 2026-12-11: agreed with the person to close as `done` (work shipped, no open children), but a planner cannot close it (review needs a different session). Labelled `close-as-done` until Chitty offers a direct close; see the inbox suggestion about closing grouping tickets.

## Summary

All child tickets done; the work shipped.

## History

- 2026-11-23T10:24:20Z witty-russet-gannet → backlog
- 2026-11-23T10:24:21Z witty-russet-gannet: changed notes
- 2026-11-23T10:40:11Z witty-russet-gannet: changed title, description
- 2026-12-11T23:52:57Z witty-amber-marten: changed owner
- 2026-12-11T23:52:57Z witty-amber-marten backlog → review
- 2026-12-12T00:20:25Z witty-amber-marten: changed labels, notes
- 2026-12-12T00:20:25Z witty-amber-marten review → backlog
- 2026-12-12T11:54:59Z human: changed summary
- 2026-12-12T11:54:59Z human backlog → done
