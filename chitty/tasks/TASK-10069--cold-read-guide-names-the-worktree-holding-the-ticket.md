---
title: Cold-read guide names the worktree holding the ticket
status: todo
labels:
  - epic:TASK-376
created: 2026-11-27
---

## Description

While a ticket is being planned, its `cold-read` status lives only on the `plan/` branch, so `chitty guide cold-read <ID>` in the main checkout refuses ("run this in the checkout where it is being planned"), and planners add the worktree path to every reader prompt. Plan worktrees also have no `.venv`, so readers cannot run `.venv/bin/chitty` there.

Change the `role == "cold-read"` check in `guide` in `src/chitty/store.py` so the ID alone is enough. Put the choice of checkout in a small function (for example `cold_read_checkout(repo, task_id) -> Path`) that tests can call directly; `cli.py` and `run.py` keep calling `guide` unchanged.

- Ticket `cold-read` in this checkout: the checkout is `repo.root`.
- Otherwise, on the main branch only: from `repo.branch_changes(task_id)` (it takes a resolved `TaskId`), keep copies in `cold-read` whose branch has a local worktree (`git.worktree_for_branch`; remote-tracking refs have none). Exactly one: that worktree. None: today's error, unchanged. More than one: refuse, naming each worktree.
- In the cold-read guide only (other roles' output is unchanged), after `Work only on Chitty ticket <ID>.` add a paragraph: ``Work in `<checkout>` and run Chitty there as `<chitty>`.`` `<chitty>` is `Path(sys.executable).parent / "chitty"`, the rule `_agent_path` in `src/chitty/run.py` uses; like `_agent_path`, raise `ChittyError` if it is not a file.

Out of scope: running the guide from a plan worktree that does not hold the ticket; `src/chitty/roles/cold-read.md` (`TASK-561` edits it); `.claude/agents/cold-reader.md`, which `TASK-10267` updates after this lands.

## Acceptance Criteria

- [ ] Hypothesis property test `tests/test_guide_cold_read.py::test_finds_plan_worktree`: in a Git repository with `TASK-1` committed on `main` in `planning`, draw a list of 0 to 3 statuses from `STATUSES` and, for each, make a branch with a worktree under `.worktrees/` and a commit setting `TASK-1` to that status. Count the `cold-read` entries. Run `chitty guide cold-read TASK-1` in the main checkout. Exactly one: exit 0, and stdout's second paragraph names that worktree and a Chitty path that is a file. None: exit 1 with today's message (`TASK-1 is planning in this checkout, not cold-read; ...`). Several: exit 1, empty stdout, stderr names each of their worktrees. Fails today, because `main` refuses the one-branch case.
- [ ] Update `tests/test_guide_cold_read.py::test_names_the_ticket_first` and `tests/test_guide_cold_read.py::test_ticket_status` so that, when the ticket is `cold-read` in this checkout, the expected stdout has ``Work in `<repo.root>` and run Chitty there as `<chitty>`.`` as its second paragraph. They fail today, because that paragraph is missing.

## History

- 2026-11-27T08:49:06Z mellow-amber-wren → backlog
- 2026-11-27T08:49:07Z mellow-amber-wren: changed notes
- 2026-11-30T20:30:47Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:19Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T18:10:38Z kind-ebony-gannet: changed notes
- 2026-12-03T09:05:43Z plan-loop: changed owner
- 2026-12-03T09:05:43Z plan-loop to-plan → planning
- 2026-12-03T09:07:20Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T09:07:20Z plan-loop planning → cold-read
- 2026-12-03T09:09:06Z plan-loop: changed description, acceptance criteria
- 2026-12-03T09:09:06Z plan-loop cold-read → planning
- 2026-12-03T09:09:50Z plan-loop planning → cold-read
- 2026-12-03T09:10:34Z plan-loop: changed description, acceptance criteria
- 2026-12-03T09:10:34Z plan-loop cold-read → to-approve
- 2026-12-03T09:10:40Z plan-loop: changed description
- 2026-12-03T12:31:28Z human: changed owner
- 2026-12-03T12:31:28Z human to-approve → todo
