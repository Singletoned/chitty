---
title: Public-project checklist and sprint review
status: done
labels:
  - epic:public-face
created: 2026-12-17
moved_from: TASK-BGSP6S
---

## Description

Context: Ed promotes this repository on his CV, so its GitHub page is what recruiters and hiring engineers see. It needs to look like a solid, maintained open-source project. Found in a review of github.com/singletoned on 2026-12-17. A standard public-project checklist is being written in chitty; follow it once it exists.

Ed wants one checklist every project follows so its public GitHub/PyPI face stays professional, living in chitty for now, and an end-of-sprint (or release-cycle) session that runs it. Items found missing across chitty, taidy, make-mate and sump on 2026-12-17: main pushed; CI check workflow on push/PR and all workflows green; GitHub About box (description, homepage, topics); README badges (CI, PyPI, Python versions, licence); README opens with one sentence plus a demo, then install and quick start; planning docs under docs/ not the root; GitHub Release with notes per tag and a CHANGELOG; PyPI author, summary and URLs consistent with GitHub; lowercase project name everywhere; LICENSE present. Automate whatever can be checked deterministically (e.g. a script using gh and the PyPI JSON API) and leave only judgement items to agents. Then tell taidy, make-mate and sump to adopt it.

## Notes

### 2026-12-17T20:20:52Z able-zinc-jay

Suggestion origin: /Users/singletoned/src/singletoned/cv

## Summary

Done on hotfix/public-face: docs/public-project-checklist.md and scripts/public_check.py (deterministic items). taidy, make-mate and sump were sent suggestions to adopt it.

## History

- 2026-12-17T20:20:51Z able-zinc-jay → backlog
- 2026-12-17T20:20:52Z able-zinc-jay: changed notes
- 2026-12-17T20:22:41Z able-zinc-jay: changed labels
- 2026-12-17T20:22:52Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-BGSP6S
- 2026-12-17T20:54:03Z human: changed summary
- 2026-12-17T20:54:03Z human backlog → done
