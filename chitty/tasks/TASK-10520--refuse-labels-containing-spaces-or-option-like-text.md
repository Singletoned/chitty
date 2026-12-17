---
title: Refuse labels containing spaces or option-like text
status: todo
labels:
  - bug
priority: medium
created: 2026-12-16
moved_from: TASK-RMT953
---

## Description

A shell script in another project passed an unsplit variable to `chitty add`, so `-l` received `' epic:s3-episode-storage -s planning -p medium'` as one label. Chitty stored it: five tickets got that label, stayed `todo` instead of `planning`, and had no priority. Each one needed a manual edit to repair. Nobody means to create a label like that, so Chitty should refuse it with a clear error.

Every label a person or agent types goes through `parse_label` in `src/chitty/model.py`: `add`, `edit --add-label`/`--rm-label` and `list -l`, on the command line and over MCP. Its existing prefix errors stay. After it converts `+`, `#` and `@` short forms, also check the stored form:

- An owner label starts with `owner:`; its name is the text after that. Refuse it when the name starts with `-` or whitespace. Inner spaces stay allowed: archived tickets in other projects store `owner:Ed Singleton`.
- Any other label is a keyword label. Refuse it when it starts with `-` or contains whitespace anywhere.

The error includes `repr` of the input, like the existing `invalid label` error, and is raised before anything is written.

Out of scope: checking labels already stored in ticket files (`Frontmatter` validation and `chitty check`). Changing that would make existing tickets fail to read.

## Acceptance Criteria

- [ ] Property test in `tests/test_label_syntax.py` (Hypothesis): over label inputs in every short form that `model.parse_label` accepts today, it now raises `ChittyError` with `repr` of the input in the message when the rules above refuse the stored form, and otherwise returns the same result as today. Update existing tests in the file that expect refused inputs to succeed.
- [ ] CLI test in `tests/test_label_syntax.py`: `chitty add` with `-l ' epic:x -s planning -p medium'` exits 1 and creates no ticket, and `chitty edit <ID> --add-label 'a b'` exits 1 and leaves the ticket file unchanged. Both outputs name the refused label.
- [ ] Regression test in `tests/test_label_syntax.py`: `chitty add -l '@Ed Singleton'` still succeeds and stores `owner:Ed Singleton`.

## History

- 2026-12-16T20:54:53Z golden-white-urchin → backlog
- 2026-12-16T20:54:55Z golden-white-urchin: changed notes
- 2026-12-16T20:59:02Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:02Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-RMT953
- 2026-12-17T11:18:57Z plan-loop: changed owner
- 2026-12-17T11:18:57Z plan-loop to-plan → planning
- 2026-12-17T11:19:54Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T11:19:59Z plan-loop planning → cold-read
- 2026-12-17T11:20:19Z plan-loop: cold read
- 2026-12-17T11:20:20Z plan-loop cold-read → planning
- 2026-12-17T11:20:32Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:20:33Z plan-loop planning → cold-read
- 2026-12-17T11:21:02Z plan-loop: cold read
- 2026-12-17T11:21:03Z plan-loop cold-read → planning
- 2026-12-17T11:21:14Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:21:15Z plan-loop planning → cold-read
- 2026-12-17T11:21:34Z plan-loop: cold read
- 2026-12-17T11:21:35Z plan-loop cold-read → planning
- 2026-12-17T11:21:38Z plan-loop planning → to-approve
- 2026-12-17T11:21:54Z plan-loop: changed owner
- 2026-12-17T17:31:42Z human to-approve → todo
