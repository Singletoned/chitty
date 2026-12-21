---
title: 'Return to planning: keep removed branch commits reachable'
status: to-approve
labels:
  - bug
priority: medium
difficulty: low
created: 2026-12-21
moved_from: TASK-VT4BHV
---

## Description

When a ticket goes back to planning, `_return_to_planning` in `src/chitty/run.py` force-deletes its branch and lists the branch's code commits in a note: "Earlier work, oldest first (git cherry-pick if useful)". Nothing then refers to those commits, so `git gc` may delete them (after two weeks by default) and the cherry-pick the note offers stops working.

Change: when there are code commits, keep a Git ref to the branch's work, and name the ref in that note.

- **Name:** `refs/chitty/returned/<ID>/<hash>`, where `<hash>` is the full hash of the last code commit the note lists. A ticket can be returned more than once, so a name with only the ID would lose the earlier attempt. The branch tip is not used in the name because adding the note moves it, and a resumed return would then write a second note.
- **Target:** the branch tip when the ref is set (before or, on a resumed return, after the note commit), so every listed commit is reachable even if the branch contains merges.
- **When:** before the note is written, so a note never names a missing ref. Setting it again when an interrupted return resumes is harmless.
- The rest of the note, including the list of hashes, stays as it is.

A branch with no code commits gets no ref and no note, as today.

Update the sentence that says code commit hashes are kept in a note, in `src/chitty/roles/review.md` and `docs/plan/pipeline-and-feedback.md`, to say a ref keeps the commits. Change a few words only; do not add a sentence.

Out of scope: deleting old refs (they cost little, and a person can use `git update-ref -d`), pushing them to a remote, and restoring commits from returns made before this change.

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_return_to_planning_keeps_every_attempt`: return TASK-1 with `_return_to_planning` twice, each time from a new `task-1` branch with a different code commit followed by a commit that changes only the ticket. After each return, `refs/chitty/returned/TASK-1/<code commit hash>` points to the branch tip recorded before the return. After both, run `git reflog expire --expire=now --all` and `git gc --prune=now`: both code commits still exist (`git cat-file -e`) and the ticket on `main` names both refs. Not a property test: the attempts are independent, so two show the rule.
- [ ] `tests/test_recall.py::test_apply_recall_recovery` also asserts, for a code branch, that `refs/chitty/returned/TASK-1/<code commit hash>` exists at the `code-note` interruption (just after the note is committed), and that after recovery from every interruption point it is the only ref under `refs/chitty/returned/TASK-1/` and the ticket's note names it. For a ticket-only branch, no such ref exists.
- [ ] Regression tests: `tests/test_run_return_to_planning.py` and `tests/test_run_lands_ticket_only_branch.py` pass unchanged.

## History

- 2026-12-21T20:41:53Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:53Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:41Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:41Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-VT4BHV
- 2026-12-21T21:49:24Z plan-loop to-plan → planning
- 2026-12-21T21:50:22Z plan-loop: replaced notes; changed difficulty, description
- 2026-12-21T21:50:24Z plan-loop: changed acceptance criteria
- 2026-12-21T21:50:25Z plan-loop: changed acceptance criteria
- 2026-12-21T21:50:26Z plan-loop: changed acceptance criteria
- 2026-12-21T21:50:27Z plan-loop planning → cold-read
- 2026-12-21T21:50:46Z plan-loop: cold read
- 2026-12-21T21:50:47Z plan-loop cold-read → planning
- 2026-12-21T21:50:55Z plan-loop: changed acceptance criteria
- 2026-12-21T21:50:57Z plan-loop: changed acceptance criteria
- 2026-12-21T21:50:58Z plan-loop: changed description
- 2026-12-21T21:50:59Z plan-loop planning → cold-read
- 2026-12-21T21:51:17Z plan-loop: cold read
- 2026-12-21T21:51:17Z plan-loop cold-read → planning
- 2026-12-21T21:51:27Z plan-loop planning → to-approve
