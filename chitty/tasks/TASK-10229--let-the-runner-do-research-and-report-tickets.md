---
title: Let the runner do research and report tickets
status: backlog
created: 2026-12-02
---

## Description

In `~/src/efficio/tiro` I planned three research tickets (TASK-1 security review of a third-party library, TASK-2 and TASK-3 trials of two tools), each producing a report in `docs/research/`. Following `chitty guide plan`, they are labelled and owned `untestable`. As a result `chitty next` says `no next ticket` and the runner will never pick them up: a human has to start an agent by hand for each. That is the most automatable kind of work, and it is the kind least needing a criterion-by-criterion review.

Suggestion: distinguish "untestable wording change needing human judgement" from "report that an agent can write unattended". For example a `report` label that the runner works like any ticket but whose review only checks the report exists, follows the requested structure and cites evidence; or let `untestable` tickets run with review skipped and the human closing them after reading. Whichever, `chitty guide plan` should say which to use for research tickets.

## Notes

### 2026-12-02T15:48:24Z kind-ebony-gannet

Suggestion origin: tiro

## History

- 2026-12-02T15:48:24Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:24Z kind-ebony-gannet: changed notes
