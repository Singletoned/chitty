---
title: "Cold-read guide: include the ticket text"
status: todo
created: 2026-12-04
---

## Description

Cold readers read the wrong copy of the ticket. `chitty guide cold-read <ID>` already prints "Work in `<checkout>`" for the checkout where the ticket is `cold-read` (`cold_read_checkout` in `src/chitty/store.py`), but on 2026-12-04 the Haiku `cold-reader` agent twice ran `chitty show` in the main checkout anyway. It reported "no Acceptance Criteria" for tickets that had them, wasting a cold-read round each time. Telling the reader where to look is not enough.

Make the guide carry the ticket. In `guide()` in `src/chitty/store.py`, when the role is `cold-read` and an ID is given, read the ticket from the checkout `cold_read_checkout` returns (`Repo.open(checkout).find(task_id)`, which raises `SourceConflict` on a conflicted copy, so nothing conflicted is embedded) and append, after the guide text:

```
## Ticket <ID>: <title>

## Description

<Task.section("Description")>

## Acceptance Criteria

<Task.section("Acceptance Criteria")>
```

Use each section body from `Task.section` (which trims blank lines) under a rebuilt `## <name>` heading; leave out a section the ticket lacks. Leave out Notes and History. `chitty cold-read` builds its prompt from `guide()` (`src/chitty/run.py`), so it gets the ticket too.

In `src/chitty/roles/cold-read.md`, replace "Read the ticket with `chitty show <ID>`." with: "The ticket follows this guide: work from that copy only. Without it, read the ticket with `chitty show <ID>`."

Update `tests/test_guide_cold_read.py::test_names_the_ticket_first` and `tests/test_guide_cold_read.py::test_ticket_status`, which compare the whole output, to expect the appended ticket.

Out of scope: `.claude/agents/cold-reader.md`; Pi prompts.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_guide_cold_read.py::test_guide_embeds_the_cold_read_copy`, built like `test_finds_plan_worktree` but also drawing the main copy's status, and giving each copy a Description and criterion containing its own index: whenever exactly one copy (main or a worktree) is `cold-read`, `chitty guide cold-read TASK-1` run in the main checkout prints that copy's Description and criterion, and no other copy's.
- [ ] Regression tests: `tests/test_guide_cold_read.py::test_finds_plan_worktree` passes.

## History

- 2026-12-04T20:05:28Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:28Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:42Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:03:42Z sunny-fawn-kestrel backlog → dropped
- 2026-12-04T21:05:39Z sunny-fawn-kestrel: changed notes, summary
- 2026-12-04T21:05:39Z sunny-fawn-kestrel dropped → planning
- 2026-12-04T21:13:00Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:13:03Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:13:06Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:13:09Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:13:09Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:14:41Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:14:41Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:14:44Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:14:44Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:15:27Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:15:27Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:15:32Z sunny-fawn-kestrel planning → todo
