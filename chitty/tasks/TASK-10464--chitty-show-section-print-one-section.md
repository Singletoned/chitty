---
title: '`chitty show --section`: print one section'
status: done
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

- [x] Property test in `tests/test_show_section.py` (Hypothesis): for generated tickets with any mix of sections, and every non-empty section, `chitty show <ID> --section <name>` prints the same text as that section's body in `chitty show <ID> --history`, and the name matches in any letter case. One example has a newer copy on another branch: the output is that copy's body, with no `changed on` line.
- [x] Test `tests/test_show_section.py::test_section_errors`: for every section name, on a ticket where that section is absent or holds only whitespace, `--section <name>` exits non-zero and the error names the section; `--section Description --json` exits non-zero as a usage error.

## Plan

Extract shared section rendering, add a case-insensitive show option with early validation and authoritative ticket lookup, and exercise section equivalence, missing sections and branch selection with property and focused tests. Update CLI design notes and run checks.

## Notes

### 2026-12-12T17:58:19Z open-lilac-marten

Decided: absent or blank Description -> preserve the parser error, which already names Description, because valid tickets require a non-empty Description. Initial tests revealed this requirement; fixtures now include a valid Description when testing other sections.

### 2026-12-12T18:09:36Z sunny-dusky-puffin

Reviewed: shared rendering and authoritative lookup meet the requirements; make check and make test passed (1985 tests).
1: pass - tests/test_show_section.py property and branch tests pass; on the merge base with PYTHONPATH set to its src, both fail with No such option --section.
2: pass - test_section_errors passes for all sections and JSON; on the merge base it fails because --section is not recognized.

## Summary

Added case-insensitive section output using shared rendering and authoritative ticket lookup, with errors for empty sections and incompatible JSON. Property and branch tests pass; make check and make test pass.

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
- 2026-12-12T17:54:40Z open-lilac-marten todo → doing
- 2026-12-12T17:56:47Z open-lilac-marten: ran work with agent_command
- 2026-12-12T17:57:05Z open-lilac-marten: wrote the plan
- 2026-12-12T17:58:19Z open-lilac-marten: changed notes
- 2026-12-12T18:01:12Z open-lilac-marten: changed summary
- 2026-12-12T18:03:17Z open-lilac-marten: changed owner
- 2026-12-12T18:03:17Z open-lilac-marten doing → review
- 2026-12-12T18:06:26Z sunny-dusky-puffin: ran review with agent_command
- 2026-12-12T18:09:36Z sunny-dusky-puffin: changed notes; ticked acceptance criteria
- 2026-12-12T18:09:36Z sunny-dusky-puffin review → done
