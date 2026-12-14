---
title: '`chitty serve` empty page: name the record folder'
status: to-approve
created: 2026-12-07
moved_from: TASK-V9MJ7Q
---

## Description

When no planning records are waiting, the `chitty serve` planning page (`/`) says "Nothing waiting for review" but not where it looked. A person who expects records cannot tell whether the page is reading the right folder. The empty state should also name the folder it reads: `<git common dir>/chitty/plan/`, as returned by `plan_directory` in `src/chitty/planning.py`.

Change `render_page` in `src/chitty/page.py` to take the record folder as a new `directory: Path` argument, and show `str(directory)`, HTML-escaped, in the empty-state card. `serve` in the same file already holds that folder as `directory`; pass it in. Update the other `render_page` callers in `tests/test_planning.py` to pass a path.

Out of scope: any mention of the old `var/plan-loop/` folder (no records are left there in this repository). The non-empty page and the `/review` page do not change.

## Acceptance Criteria

- [ ] `tests/test_planning.py::test_page_empty_state` is a Hypothesis property test: for a directory built from generated path components (with explicit examples containing `<`, `&` and quotes), `render_page` with no records gives an empty-state card that contains `html.escape(str(directory))` and "Nothing waiting for review".
- [ ] New `tests/test_planning.py::test_serve_empty_page_names_record_folder` starts `serve` as `test_page_ticket_actions` does, with no records, and checks that `GET /` shows the escaped path of `<repo>/.git/chitty/plan`.

## History

- 2026-12-07T21:40:25Z kind-ochre-toad → backlog
- 2026-12-07T21:40:25Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-V9MJ7Q
- 2026-12-07T22:21:14Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:44:44Z plan-loop: changed owner
- 2026-12-07T23:44:44Z plan-loop to-plan → planning
- 2026-12-07T23:45:37Z plan-loop: changed title, description, acceptance criteria
- 2026-12-07T23:45:47Z plan-loop: changed acceptance criteria
- 2026-12-07T23:45:57Z plan-loop: changed acceptance criteria
- 2026-12-07T23:46:05Z plan-loop: replaced notes
- 2026-12-07T23:46:07Z plan-loop planning → cold-read
- 2026-12-07T23:46:30Z plan-loop: cold read
- 2026-12-07T23:46:33Z plan-loop cold-read → planning
- 2026-12-07T23:46:45Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:46:52Z plan-loop planning → cold-read
- 2026-12-07T23:47:10Z plan-loop: cold read
- 2026-12-07T23:47:12Z plan-loop cold-read → planning
- 2026-12-07T23:47:16Z plan-loop planning → to-approve
- 2026-12-14T18:24:13Z zesty-ochre-toad: changed owner
