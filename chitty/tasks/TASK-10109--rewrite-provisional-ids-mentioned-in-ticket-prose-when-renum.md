---
title: Rewrite provisional IDs mentioned in ticket prose when renumbering
status: dropped
created: 2026-11-28
---

## Description

On 2026-11-27 a planner added `TASK-TPJJP5` on a `plan/` branch and cited it in backticks in the Description of `TASK-340` (on the same branch). `chitty renumber` renamed the ticket to `TASK-10088` but left `TASK-TPJJP5` in the `TASK-340` Description, so the reference pointed at no ticket; it was fixed by hand in a follow-up commit. Renumbering should rewrite mentions of the provisional ID in other tickets on the branch (or `chitty check` should warn about mentions of IDs that do not exist).

## Notes

Suggestion origin: chitty

## Summary

Covered by `TASK-10095` criterion 3 (renumbering by path rewrites references in tickets renumbered earlier).

## History

- 2026-11-28T13:02:05Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:05Z mellow-pearl-adder: changed notes
- 2026-11-28T19:40:50Z mellow-pearl-adder: changed summary
- 2026-11-28T19:40:50Z mellow-pearl-adder backlog → dropped
