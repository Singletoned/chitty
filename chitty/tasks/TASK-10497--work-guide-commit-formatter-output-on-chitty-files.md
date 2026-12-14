---
title: 'Work guide: commit formatter output on Chitty files'
status: to-approve
labels:
  - untestable
priority: low
created: 2026-12-12
moved_from: TASK-K6XD2H
---

## Description

In taidy, TASK-33 (switch the Markdown formatter to mdformat) sat in `blocked` for a week. Its `make check` needed `make format` to rewrite Chitty's block in `AGENTS.md` and several ticket files. The work guide (`src/chitty/roles/work.md`, line 6) says never to edit Chitty's block in `AGENTS.md` or `chitty.toml` on a ticket branch, and the guides say never to hand-edit ticket files, so the worker blocked the ticket even though a maintainer note told it to format.

Chitty already writes these files in a form mdformat leaves alone: front matter (TASK-10348), `chitty.toml` comments (TASK-10448) and the managed block (checked 2026-12-12 for both workflows). What a formatter still rewrites is free text in older tickets (indented code blocks, list spacing, backslashes) after a project adopts or upgrades a formatter. Chitty cannot make arbitrary text stable, and `autoformat` only formats files as Chitty writes them.

Change `src/chitty/roles/work.md` so that it says:

- Still never hand-edit ticket files, `chitty.toml` or Chitty's block in `AGENTS.md` on a ticket branch, and never run `chitty init` there.
- Exception: when the configured check fails because the project's own format command would rewrite those files, run that command and commit all of its changes to those files in one commit of their own, with nothing else in it.

This adds about one line to the work guide; it is worth it because it removes a block that needs a person.

Out of scope:

- Prettier stability of the managed block (prettier and mdformat disagree, as TASK-10348 found).
- Rebase conflicts when `main` edits a ticket file the branch reformatted: landing already fails loudly on them.
- The `chitty land` failure on a legacy `owner` key: it still happens, by design, and the error says to run `chitty fix`.

## Acceptance Criteria

- [ ] Regression test (passes today; guards that Chitty's block stays mdformat-stable): new test `tests/test_formatters.py::test_mdformat_leaves_managed_guide_unchanged`. For each workflow (`tickets`, `runner`), an `AGENTS.md` text holding the block as `src/chitty/store.py:3048` builds it (`GUIDE_BEGIN`, `managed_guide(workflow)`, `GUIDE_END`) is unchanged by `mdformat.text(..., options={"number": True}, extensions={"gfm", "frontmatter"})`. Fixed set of two workflows, so no property.

## Notes

### 2026-12-12T21:48:23Z golden-jade-jay

Suggestion origin: taidy

## History

- 2026-12-12T21:48:22Z golden-jade-jay → backlog
- 2026-12-12T21:48:23Z golden-jade-jay: changed notes
- 2026-12-12T21:50:46Z golden-jade-jay: changed title, priority, description
- 2026-12-12T21:50:46Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-K6XD2H
- 2026-12-12T23:12:45Z plan-loop: changed owner
- 2026-12-12T23:12:45Z plan-loop to-plan → planning
- 2026-12-12T23:14:51Z plan-loop: changed title, labels, description, acceptance criteria
- 2026-12-12T23:14:56Z plan-loop planning → cold-read
- 2026-12-12T23:15:24Z plan-loop: cold read
- 2026-12-12T23:15:25Z plan-loop cold-read → planning
- 2026-12-12T23:15:36Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:15:37Z plan-loop planning → cold-read
- 2026-12-12T23:15:58Z plan-loop: cold read
- 2026-12-12T23:15:59Z plan-loop cold-read → planning
- 2026-12-12T23:16:04Z plan-loop planning → to-approve
- 2026-12-14T18:24:17Z zesty-ochre-toad: changed owner
