---
title: Recall a ticket with `chitty edit --recall`
status: todo
labels:
  - epic:recall
created: 2026-12-12
moved_from: TASK-WMNHQ6
---

## Description

The person needs one explicit way to take any ticket back into planning, mostly during interactive planning. Today it takes different commands per status, some are refused, and a ticket left in `to-plan` is picked up again by the planning loop.

Change: `chitty edit <ID> --recall --note <why>` (or `--note-file`), in the main checkout, for any ticket not `dropped` and not `done` on `main` (a ticket `done` only on its branch, awaiting landing, can be recalled). A recall has worked only once the ticket is `planning`, owned and claimed by whoever recalled it (owner set to them, and a History transition into `planning` by them, even if it was already `planning`, so the claim rules in `src/chitty/model.py` treat them as the planner), with the note.

- **Not held:** if no run or planning session holds the ticket (run locks in `src/chitty/locks.py`, planning session locks in `src/chitty/planning.py`) and its newest copy is on `main`, it moves there at once and the command says so.
- **Held:** otherwise it writes a recall mark, a file named after the ticket ID in a `recalls/` folder under the Git common directory holding only the note in the usual note format (actor, time, text), and says the recall is requested and when it will apply. The mark is created only if none exists: while one is pending, any further recall of that ticket is refused, naming who recalled it and when. TASK-10501 applies it automatically.
- While a mark exists, moving the ticket into `review`, `done`, `to-approve` or `todo` is refused in the shared edit code every route reaches (CLI, MCP, runner). The message is written for the agent that hits it: who recalled the ticket, when and why, that its work is kept, and to commit and stop.
- `chitty list` and `chitty show` mark a ticket with a pending recall (`recalled by <actor>`), as they show `waits on`.
- `--recall` needs exactly one note and no other option. On a ticket `done` on `main` it is refused with an error saying the ticket has landed: revert its commit or add a ticket that replaces it.

Races are accepted, without new locks (the person's decision, 2026-12-12: a planner can revert a landed commit): a guarded move or session start that beats a recall goes ahead, and the mark is then applied by TASK-10501 or, if the ticket landed, reported loudly there. The mark is published atomically and never replaces another (write a temporary file, then link it into place), so readers see no mark or a complete one, and concurrent recalls leave one.

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_recall_unheld_ticket`: a Hypothesis property: for any status except `done` and `dropped`, and any reason valid as a note, recalling an unheld ticket whose newest copy is on `main` leaves it `planning`, owned and claimed by the actor, with the note, and writes no mark. After recalling a ticket another (non-human) planner claimed, the recaller can edit it and that planner is refused.
- [ ] `tests/test_recall.py::test_recall_held_ticket`: for a ticket held by a run lock, by a planning-session lock, or with its newest copy on a branch and no live hold (including `done` on its branch), recalling writes one mark holding the note, leaves `main` unchanged, and `chitty list` and `chitty show` mark it recalled; a second recall is refused naming the first; two recalls started together leave exactly one mark with one complete note, and the other is refused.
- [ ] `tests/test_recall.py::test_recalled_ticket_cannot_move_on`: for each guarded move (into `review` by CLI, `review` to `done` by MCP, `planning` to `to-approve`, `planning` to `todo`), set up so the move is otherwise valid: with a mark it fails with the explanation and leaves the ticket unchanged; without one it succeeds.
- [ ] `tests/test_recall.py::test_recall_refusals`: `--recall` without a note, with two notes, with another option, or on a `dropped` ticket is refused naming the problem; on a ticket `done` on `main` the error says to revert or replace it; a plain edit of a held ticket is refused with an error naming `--recall`.

## History

- 2026-12-12T21:43:35Z plan-loop → planning
- 2026-12-12T21:43:52Z plan-loop planning → cold-read
- 2026-12-12T21:44:23Z plan-loop: cold read
- 2026-12-12T21:44:26Z plan-loop cold-read → planning
- 2026-12-12T21:44:41Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:44:44Z plan-loop planning → cold-read
- 2026-12-12T21:45:22Z plan-loop: cold read
- 2026-12-12T21:45:24Z plan-loop cold-read → planning
- 2026-12-12T21:45:42Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:45:44Z plan-loop planning → cold-read
- 2026-12-12T21:46:18Z plan-loop: cold read
- 2026-12-12T21:46:19Z plan-loop cold-read → planning
- 2026-12-12T21:46:42Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:46:43Z plan-loop planning → cold-read
- 2026-12-12T21:47:10Z plan-loop: cold read
- 2026-12-12T21:47:11Z plan-loop cold-read → planning
- 2026-12-12T21:47:23Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:47:26Z plan-loop planning → cold-read
- 2026-12-12T21:48:00Z plan-loop: cold read
- 2026-12-12T21:48:02Z plan-loop cold-read → planning
- 2026-12-12T21:48:19Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:48:22Z plan-loop planning → cold-read
- 2026-12-12T21:48:56Z plan-loop: cold read
- 2026-12-12T21:48:58Z plan-loop cold-read → planning
- 2026-12-12T21:49:05Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:49:08Z plan-loop planning → cold-read
- 2026-12-12T21:49:42Z plan-loop: cold read
- 2026-12-12T21:49:45Z plan-loop cold-read → planning
- 2026-12-12T21:49:51Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:49:53Z plan-loop planning → cold-read
- 2026-12-12T21:50:29Z plan-loop: cold read
- 2026-12-12T21:50:31Z plan-loop cold-read → planning
- 2026-12-12T21:50:42Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:50:45Z plan-loop planning → cold-read
- 2026-12-12T21:51:19Z plan-loop: cold read
- 2026-12-12T21:51:22Z plan-loop cold-read → planning
- 2026-12-12T21:51:28Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:51:30Z plan-loop planning → cold-read
- 2026-12-12T21:51:56Z plan-loop: cold read
- 2026-12-12T21:51:58Z plan-loop cold-read → planning
- 2026-12-12T21:52:05Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:22:48Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T22:23:02Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:23:10Z plan-loop planning → cold-read
- 2026-12-12T22:23:40Z plan-loop: cold read
- 2026-12-12T22:23:42Z plan-loop cold-read → planning
- 2026-12-12T22:23:57Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:24:00Z plan-loop planning → cold-read
- 2026-12-12T22:24:45Z plan-loop: cold read
- 2026-12-12T22:24:46Z plan-loop cold-read → planning
- 2026-12-12T22:25:12Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:25:15Z plan-loop planning → cold-read
- 2026-12-12T22:25:53Z plan-loop: cold read
- 2026-12-12T22:25:55Z plan-loop cold-read → planning
- 2026-12-12T22:26:10Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:26:13Z plan-loop planning → cold-read
- 2026-12-12T22:26:46Z plan-loop: cold read
- 2026-12-12T22:26:47Z plan-loop cold-read → planning
- 2026-12-12T22:27:04Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:27:07Z plan-loop planning → cold-read
- 2026-12-12T22:27:47Z plan-loop: cold read
- 2026-12-12T22:27:49Z plan-loop cold-read → planning
- 2026-12-12T22:28:07Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:28:10Z plan-loop planning → cold-read
- 2026-12-12T22:28:44Z plan-loop: cold read
- 2026-12-12T22:28:45Z plan-loop cold-read → planning
- 2026-12-12T22:29:02Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:29:05Z plan-loop planning → cold-read
- 2026-12-12T22:29:40Z plan-loop: cold read
- 2026-12-12T22:29:41Z plan-loop cold-read → planning
- 2026-12-12T22:29:55Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:29:58Z plan-loop planning → cold-read
- 2026-12-12T22:30:28Z plan-loop: cold read
- 2026-12-12T22:30:29Z plan-loop cold-read → planning
- 2026-12-12T22:30:41Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:30:42Z plan-loop planning → cold-read
- 2026-12-12T22:31:16Z plan-loop: cold read
- 2026-12-12T22:31:17Z plan-loop cold-read → planning
- 2026-12-12T22:31:29Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:31:31Z plan-loop planning → cold-read
- 2026-12-12T22:32:01Z plan-loop: cold read
- 2026-12-12T22:32:03Z plan-loop cold-read → planning
- 2026-12-12T22:32:10Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:32:11Z plan-loop planning → cold-read
- 2026-12-12T22:32:46Z plan-loop: cold read
- 2026-12-12T22:32:48Z plan-loop cold-read → planning
- 2026-12-12T22:33:00Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:33:01Z plan-loop planning → cold-read
- 2026-12-12T22:33:36Z plan-loop: cold read
- 2026-12-12T22:33:37Z plan-loop cold-read → planning
- 2026-12-12T22:33:46Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:33:48Z plan-loop planning → cold-read
- 2026-12-12T22:34:19Z plan-loop: cold read
- 2026-12-12T22:34:21Z plan-loop cold-read → planning
- 2026-12-12T22:34:32Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:35:13Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:35:17Z plan-loop planning → cold-read
- 2026-12-12T22:36:15Z plan-loop: cold read
- 2026-12-12T22:36:17Z plan-loop cold-read → planning
- 2026-12-12T22:36:23Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:36:24Z plan-loop planning → cold-read
- 2026-12-12T22:36:58Z plan-loop: cold read
- 2026-12-12T22:36:59Z plan-loop cold-read → planning
- 2026-12-12T22:37:06Z plan-loop: replaced notes
- 2026-12-12T22:37:06Z plan-loop planning → to-approve
- 2026-12-12T22:37:17Z plan-loop: renumbered from TASK-WMNHQ6
- 2026-12-12T23:39:39Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T23:39:54Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:40:44Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:40:44Z plan-loop to-approve → planning
- 2026-12-12T23:41:16Z plan-loop planning → cold-read
- 2026-12-12T23:42:03Z plan-loop: cold read
- 2026-12-12T23:42:04Z plan-loop cold-read → planning
- 2026-12-12T23:42:31Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:42:35Z plan-loop planning → cold-read
- 2026-12-12T23:43:03Z plan-loop: cold read
- 2026-12-12T23:43:04Z plan-loop cold-read → planning
- 2026-12-12T23:43:24Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:43:27Z plan-loop planning → cold-read
- 2026-12-12T23:44:08Z plan-loop: cold read
- 2026-12-12T23:44:09Z plan-loop cold-read → planning
- 2026-12-12T23:44:22Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:44:23Z plan-loop planning → cold-read
- 2026-12-12T23:44:53Z plan-loop: cold read
- 2026-12-12T23:44:54Z plan-loop cold-read → planning
- 2026-12-12T23:45:02Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:45:04Z plan-loop planning → cold-read
- 2026-12-12T23:45:36Z plan-loop: cold read
- 2026-12-12T23:45:37Z plan-loop cold-read → planning
- 2026-12-12T23:45:43Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:45:48Z plan-loop: replaced notes
- 2026-12-12T23:45:48Z plan-loop planning → to-approve
- 2026-12-14T11:49:45Z human to-approve → todo
