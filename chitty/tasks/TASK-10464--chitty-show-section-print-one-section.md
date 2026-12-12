---
title: '`chitty show --section`: print one section'
status: todo
labels:
  - epic:ticket-reading
priority: medium
created: 2026-12-11
moved_from: TASK-VJ34P7
---

## Description

Agents read ticket files with `awk` or `sed` to get one section, because `chitty show` prints everything, including long notes. Reading files directly gives stale text when a newer copy is on a ticket branch. `chitty show` already chooses the right copy; `--section` uses the same choice.

Add `chitty show <ID> --section <name>`. It prints only the body of that section, rendered exactly as plain `chitty show --history` renders it, with no heading, frontmatter or trailing lines such as `running:` or `conflict:`. Names are the `SectionName` values in `src/chitty/model.py` (`Description`, `Acceptance Criteria`, `Questions`, `Plan`, `Notes`, `Summary`, `History`), matched case-insensitively. Criteria and questions stay numbered. History is printed in full. A section that is absent or holds only whitespace exits non-zero with an error that names the section. `--section` with `--json` is a usage error.

Move the section-body rendering (the criteria, questions and plain-section branches in `_format` in `src/chitty/cli.py`) into a function that both use, so the two outputs cannot drift apart. Headings and the short history summary stay in `_format`.

Out of scope: frontmatter fields (`chitty show --json` has them), several `--section` options, and the MCP `show` tool.

## Acceptance Criteria

- [ ] Property test in `tests/test_show_section.py` (Hypothesis): for generated tickets with any mix of sections, and every non-empty section, `chitty show <ID> --section <name>` prints the same text as that section's body in `chitty show <ID> --history`, and the name matches in any letter case. One example has a newer copy on another branch: the output is that copy's body, with no `changed on` line.
- [ ] Test `tests/test_show_section.py::test_section_errors`: for every section name, on a ticket where that section is absent or holds only whitespace, `--section <name>` exits non-zero and the error names the section; `--section Description --json` exits non-zero as a usage error.

## History

- 2026-12-11T10:17:53Z youthful-russet-wren → to-plan
- 2026-12-11T10:18:12Z youthful-russet-wren: renumbered from TASK-VJ34P7
- 2026-12-12T10:52:23Z plan-loop: changed owner
- 2026-12-12T10:52:23Z plan-loop to-plan → planning
- 2026-12-12T10:53:53Z plan-loop: changed title, labels, description, acceptance criteria
- 2026-12-12T10:54:22Z plan-loop planning → cold-read
- 2026-12-12T10:54:47Z plan-loop: cold read
- 2026-12-12T10:54:49Z plan-loop cold-read → planning
- 2026-12-12T10:54:58Z plan-loop: changed description, acceptance criteria
- 2026-12-12T10:55:04Z plan-loop planning → cold-read
- 2026-12-12T10:55:34Z plan-loop: cold read
- 2026-12-12T10:55:35Z plan-loop cold-read → planning
- 2026-12-12T10:55:46Z plan-loop: changed description, acceptance criteria
- 2026-12-12T10:55:48Z plan-loop planning → cold-read
- 2026-12-12T10:56:22Z plan-loop: cold read
- 2026-12-12T10:56:23Z plan-loop cold-read → planning
- 2026-12-12T10:56:32Z plan-loop: changed description, acceptance criteria
- 2026-12-12T10:56:34Z plan-loop planning → cold-read
- 2026-12-12T10:56:56Z plan-loop: cold read
- 2026-12-12T10:56:57Z plan-loop cold-read → planning
- 2026-12-12T10:57:02Z plan-loop planning → to-approve
- 2026-12-12T11:14:08Z human to-approve → todo
- 2026-12-12T17:05:48Z lively-bronze-quail: changed owner
