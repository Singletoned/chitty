---
title: Recall a running ticket with `chitty edit --recall`
status: to-approve
labels:
  - epic:recall
created: 2026-12-12
moved_from: TASK-WMNHQ6
---

## Description

A planner needs to take back a ticket that an agent is working on or reviewing, without stopping that agent (the person's rule, 2026-12-12: one agent must not kill a sibling agent's process except in an emergency). Today `chitty edit` refuses: the newest copy is on the ticket's branch (`_require_current_version`, `src/chitty/store.py`).

Change:

- `chitty edit <ID> --recall --note <why>` (or `--note-file`), in the main checkout, marks a ticket recalled when its newest copy is on its own branch in `doing` or `review`. The mark is a file named after the ticket ID in a `recalls/` folder under the Git common directory (beside the run locks, `src/chitty/locks.py`), so every worktree sees it; it holds only the note, in the usual note format. Everything else stays in the ticket. A second recall replaces the first.
- `--recall` needs exactly one note, valid under the usual note rules, and no other option. On a ticket in any other status it is refused; for a `done` ticket the error says it is too late and to add a new ticket that replaces its code.
- Without `--recall`, the existing refusal for a running ticket names `--recall`.
- Moving a recalled ticket into `review` or `done` is refused in the shared edit code in `src/chitty/store.py` that every route (CLI, MCP, runner) reaches, including `Repo.edit_current`. The message is written for the agent that hits it: who recalled the ticket, when and why, that its work is kept, and that it should commit and stop because the ticket is being taken back for planning. Recalls and moves into `review` or `done` take a per-ticket write lock (not the run lock, which the runner holds all session), held from loading the ticket through writing the mark or committing the edit. A recall may wait while a move to `review` runs its check; that is acceptable. The runner lands only tickets that reached `done`, so it needs no gate of its own; Manual `chitty land` of a branch with code already requires `done` (`land_branch` in `src/chitty/run.py`), so it needs no gate either. Landing a ticket-only branch stays allowed: it carries no code, and the runner's return to planning (TASK-10501) uses it. Take the ticket lock before any checkout lock, so the two cannot deadlock. Recall requires `autocommit = true` (otherwise refused, naming it), so the branch holds the latest status. Returning the ticket is TASK-10501; this ticket supplies the mark, the refusals and the message.
- Plain `chitty show` says the ticket is recalled, by whom and why.

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_recall_marks_ticket`: a Hypothesis property: for any two distinct reasons valid as notes, passed by `--note` or `--note-file`, recalling a ticket in `doing` or `review` twice exits 0 each time, leaves `main` unchanged, and `chitty show` in both the main checkout and the ticket worktree reports exactly one recall, whose actor and reason are the second's.
- [ ] `tests/test_recall.py::test_recall_refusals`: `--recall` without a note, with two notes, with another option, or on a `todo` ticket, or with autocommit off, is refused naming the problem; on a `done` ticket the error says to add a replacement ticket; a plain `--title` edit of a running ticket is refused with an error naming `--recall`.
- [ ] `tests/test_recall.py::test_gates_refuse_recalled_ticket`: with the ticket recalled and every other precondition met, moving the ticket into `review`, from `review` to `done`, and directly from `doing` to `done`, through both the CLI and MCP, each fail with the explanation above and change nothing; without the recall each succeeds. With two processes overlapping (one held inside the locked section while the other starts): recall then move (to `review` or `done`) refuses the move and keeps the mark; `done` then recall refuses the recall and writes no mark; `review` then recall succeeds both.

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
