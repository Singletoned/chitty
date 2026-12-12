---
title: 'Landing: ignore untracked files in the main checkout'
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-EQHDZW
---

## Description

`chitty land` refuses to fast-forward `main` when the main checkout has untracked files, even ones the landing never touches. In tiro on 2026-12-12 the person's own files (`projects.md`, `projects-handover.docx` and an Office lock file `~$ojects.docx`) stopped a `hotfix/` landing, and the agent had to run `git merge --ff-only` by hand.

The refusal is `git.require_clean` in `src/chitty/git.py`, called by `src/chitty/land.py` and by the runner's landing in `src/chitty/run.py`. A fast-forward only conflicts with an untracked file when the incoming commits add the same path, and `git merge --ff-only` already refuses loudly in that case.

Change: when landing, ignore untracked files and refuse only for modified or staged tracked files. Let Git refuse when an incoming commit would overwrite an untracked file, with its error shown.

Out of scope: the other `require_clean` callers (`chitty import`).

## Notes

### 2026-12-12T21:48:25Z golden-jade-jay

Suggestion origin: tiro

## History

- 2026-12-12T21:48:25Z golden-jade-jay → backlog
- 2026-12-12T21:48:25Z golden-jade-jay: changed notes
- 2026-12-12T21:50:31Z golden-jade-jay: changed title, priority, description
- 2026-12-12T21:50:31Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-EQHDZW
- 2026-12-12T23:02:38Z plan-loop: changed owner
- 2026-12-12T23:02:38Z plan-loop to-plan → planning
