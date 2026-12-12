---
title: 'Agents read ticket files directly: cover why'
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-11
moved_from: TASK-VJ34P7
---

## Description

Agents bypass `chitty list --all --search` and `chitty show` and read ticket files with shell tools. In circuitry on 2026-12-10 this gave a stale status: a file in the main checkout said `todo` while the newest copy on a ticket branch said `to-plan`. Claude Code transcripts (`~/.claude/projects/*/*.jsonl`) show these needs, most common first:

1. Find a ticket's file, or whether it exists in this checkout: `ls chitty/tasks | grep TASK-N`.
2. Read one part: `awk '/^## Description/,/^## Notes/'`, or `sed -n 3,6p` for status. `chitty show` prints everything, including long notes.
3. Several tickets at once: shell loops over IDs; `chitty show` takes one ID.
4. Another branch's copy or past versions: `git show <branch>:<file>`, `git log -- <file>`.
5. Line numbers for a reported problem: `grep -n` for broken backticks, because `chitty check` gives no line.

`chitty list --search` matches one substring in title and body and prints titles only, so it answers none of these.

Next step: one small ticket each, likely `chitty show` taking several IDs, `chitty show --section <name>`, and line numbers in `chitty check` problems; check whether `chitty show` already covers 1 and 4.

## History

- 2026-12-11T10:17:53Z youthful-russet-wren → to-plan
- 2026-12-11T10:18:12Z youthful-russet-wren: renumbered from TASK-VJ34P7
- 2026-12-12T10:52:23Z plan-loop: changed owner
- 2026-12-12T10:52:23Z plan-loop to-plan → planning
