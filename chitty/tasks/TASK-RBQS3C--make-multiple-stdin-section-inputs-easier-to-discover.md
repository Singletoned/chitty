---
title: Make multiple stdin section inputs easier to discover
status: dropped
created: 2026-12-16
provisional: true
---

## Description

While blocking a task, I tried to provide summary and note together using two stdin file options. The CLI rejected this and required a second command using sections-file. Consider showing the required sections-file syntax in the error so the recovery takes one step.

## Notes

### 2026-12-16T20:54:44Z golden-white-urchin

Suggestion origin: plinth

## Summary

Already done: the two-stdin error now says to use `--sections-file -`.

## History

- 2026-12-16T20:54:42Z golden-white-urchin → backlog
- 2026-12-16T20:54:44Z golden-white-urchin: changed notes
- 2026-12-16T20:58:25Z golden-white-urchin: changed summary
- 2026-12-16T20:58:25Z golden-white-urchin backlog → dropped
