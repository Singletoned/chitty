---
title: '`chitty insist`: add a `to-plan` ticket to another project'
status: todo
labels:
  - epic:cross-project
priority: high
depends_on:
  - TASK-10467
created: 2026-12-11
moved_from: TASK-ZWNK6R
---

## Description

`chitty suggest` is fire-and-forget: the receiver may ignore it, and nothing can wait on it. When a ticket needs another project's work (Echonomicon's `HUMAN-9` needs plinth to build a bucket import, IAM users and CloudFront), the requester should put a ticket in that project's backlog and wait on it with a cross-project `depends_on` (`TASK-10467`).

New command `chitty insist PROJECT TITLE` with `-d/--description` or `--description-file` (one is required). Before touching anything it refuses, with a clear error:

- invalid title or description, by the rules `chitty add` uses;
- a `PROJECT` that is not a registered name: `unknown project 'x'; known projects: a, b` (paths are not accepted);
- a registration with no usable checkout (empty or missing path, or no Chitty configuration there), naming the path;
- a target that is this repository, or a current repository with no configured `project` name;
- a target whose ticket prefix is one of this repository's current or old prefixes: `plinth uses prefix TASK, which is also this repository's; give one of them a unique prefix (see chitty init)`;
- a target whose prefix is shared by registered projects, with the shared-prefix error of `TASK-10467` (factor the prefix lookup out of its helper so both use it).

Then, in the target's main checkout, it creates a plan worktree as `chitty worktree plan` does, add the ticket with status `to-plan` and label `requested-by:<this project's name>`, and land it with the plan-landing code (`chitty land`). Landing renumbers the provisional ID and records it as `moved_from`; the final ID is the ticket on the target's main branch with that `moved_from`. It prints the final ID and the next step: `add it with: chitty edit <your ticket> --depends-on <ID>`. It changes nothing in the current repository, so it works from any worktree. On a failure after the worktree is created, the error names the worktree, and the final ID if the ticket is already on the target's main branch.

The receiving project's planner treats it like any `to-plan` ticket: rewrites or splits it and moves it on, or drops it with a summary; the requester then sees `waits on <ID> (dropped)`.

Add one line to the guide (`src/chitty/guide.md`) next to `chitty suggest`: use `chitty insist` when a ticket needs another project's work, then add the printed ID to `depends_on`. Keep `cli.py` thin: the steps live in `store.py`.

## Acceptance Criteria

- [ ] `tests/test_insist.py::test_insist_lands_ticket_in_other_project`: a Hypothesis property over titles and multi-line descriptions valid for `chitty add` (including punctuation and backticks), with two registered repositories with distinct prefixes (temporary `XDG_DATA_HOME`): `chitty insist plinth <title> --description-file -` run in the first prints an ID that `chitty show` in the second finds on its main branch, with status `to-plan`, that title and description, label `requested-by:<first project>`, and `moved_from` set; the first repository's commits and working tree are unchanged; the second has no leftover plan worktree.
- [ ] `tests/test_insist.py::test_insist_refusals`: each refusal above (with both prefix cases: the requester's own prefix, and one shared by two registered projects) prints its error and creates no worktree or commit in either repository.

## History

- 2026-12-11T09:39:34Z youthful-russet-wren → backlog
- 2026-12-11T09:39:35Z youthful-russet-wren: changed notes
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-ZWNK6R
- 2026-12-11T10:17:50Z youthful-russet-wren: replaced notes; changed title, priority, description
- 2026-12-11T10:18:00Z youthful-russet-wren backlog → to-plan
- 2026-12-11T23:13:34Z youthful-russet-wren: changed title, labels, dependencies, description, acceptance criteria
- 2026-12-11T23:13:34Z youthful-russet-wren to-plan → planning
- 2026-12-11T23:15:15Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:15:48Z youthful-russet-wren: cold read
- 2026-12-11T23:15:49Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:16:49Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:18:15Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:18:50Z youthful-russet-wren: cold read
- 2026-12-11T23:18:51Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:19:53Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:21:30Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:22:01Z youthful-russet-wren: cold read
- 2026-12-11T23:22:02Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:22:09Z youthful-russet-wren: changed description
- 2026-12-11T23:22:13Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:22:47Z youthful-russet-wren: cold read
- 2026-12-11T23:22:48Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:22:54Z youthful-russet-wren: changed description
- 2026-12-11T23:22:57Z youthful-russet-wren planning → todo
