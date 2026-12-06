---
title: 'Cold-read guide: include the ticket text'
status: planning
owner: plan-loop
created: 2026-12-04
---

## Description

Cold readers read the wrong copy of the ticket. `chitty guide cold-read <ID>` already prints "Work in `<checkout>`" for the checkout where the ticket is `cold-read` (`cold_read_checkout` in `src/chitty/store.py`), but on 2026-12-04 the Haiku `cold-reader` agent twice ran `chitty show` in the main checkout anyway. It reported "no Acceptance Criteria" for tickets that had them, wasting a cold-read round each time. Telling the reader where to look is not enough.

Make the guide carry the ticket. In `guide()` in `src/chitty/store.py`, when the role is `cold-read` and an ID is given, read the ticket with `Repo.open(checkout).find_for_show(task_id)`, where `checkout` is what `cold_read_checkout` returns. That is the copy `chitty show` prints in that checkout: the working-tree draft in a plan or ticket worktree, the selected source in the main checkout. This is the path `chitty show` uses; a worker found `find` returned main's copy in a plan worktree.

Append, after the guide text:

```
## Ticket <ID>: <title>

## Description

<Task.section("Description")>

## Acceptance Criteria

<Task.section("Acceptance Criteria")>
```

Use each section body from `Task.section` under a rebuilt `## <name>` heading; leave out a section the ticket lacks. Leave out Plan, Notes and History. `chitty cold-read` builds its prompt from `guide()` (`src/chitty/run.py`), so it gets the ticket too.

In `src/chitty/roles/cold-read.md`, replace "Read the ticket with `chitty show <ID>`." with: "The ticket follows this guide: work from that copy only. Without it, read the ticket with `chitty show <ID>`."

Update `tests/test_guide_cold_read.py::test_names_the_ticket_first` and `tests/test_guide_cold_read.py::test_ticket_status`, which compare the whole output, to expect the appended ticket.

Out of scope: `.claude/agents/cold-reader.md`; Pi prompts; changing source selection in `find`.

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
- 2026-12-04T23:48:01Z able-hazel-puffin todo → doing
- 2026-12-04T23:50:04Z able-hazel-puffin: wrote the plan
- 2026-12-04T23:52:08Z able-hazel-puffin: changed notes
- 2026-12-04T23:52:15Z able-hazel-puffin: changed owner, notes
- 2026-12-04T23:52:15Z able-hazel-puffin doing → to-plan
- 2026-12-06T13:17:26Z plan-loop: changed owner
- 2026-12-06T13:17:26Z plan-loop to-plan → planning
- 2026-12-06T13:18:09Z plan-loop: changed description
- 2026-12-06T13:18:22Z plan-loop: replaced notes; wrote the plan
- 2026-12-06T13:18:22Z plan-loop planning → cold-read
- 2026-12-06T13:19:18Z plan-loop: changed description
- 2026-12-06T13:21:36Z plan-loop: changed description
- 2026-12-06T13:21:36Z plan-loop cold-read → to-approve
- 2026-12-06T14:58:01Z plan-loop to-approve → planning
