---
title: 'Sections file: parse several text fields'
status: todo
created: 2026-12-05
moved_from: TASK-XC2ZJK
---

## Description

Agents pass text containing backticks through a file option with `-` and a heredoc, as `AGENTS.md` and `chitty guide plan` advise. A command has one stdin, so a ticket needing a description and criteria needs two stdin reads, which `_check_stdin_files` in `src/chitty/cli.py` refuses. This happened on 2026-12-05 while planning `epic:plan-loop`, and was reported before as `TASK-10128` and `TASK-10343`. The fix is one file holding several sections (next tickets wire it into `add` and `edit`); this ticket adds its parser.

Add two pure functions to `src/chitty/model.py`:

- `parse_sections_file(text) -> SectionsInput`: a frozen dataclass with `description`, `plan`, `note`, `summary` (`str | None`) and `criteria`, `questions` (`tuple[str, ...]`, empty when absent).
- `render_sections_file(SectionsInput) -> str`, the inverse.

Parse with `_split_sections(lines, 1)`, which already refuses text before the first `##`, unknown and repeated sections, `#` and setext headings, and keeps `###` headings and `##` lines inside code fences as content. Mapping:

Each section's lines include its `## ` heading line; drop it first.

- `## Description`, `## Plan`, `## Summary`: the section text, trimmed of surrounding blank lines. An absent section gives `None`.
- `## Notes`: the whole section as one note, trimmed the same way. `###` lines in it are plain text.
- `## Acceptance Criteria`, `## Questions`: one item per line that starts with `- `, `* ` or `1. ` (any number); blank lines are skipped. Any other line is an error: items are one line each, as task-file criteria are.

Also refuse, as `TaskError` naming the section: `## History`, and an empty section.

Out of scope: the command-line options (next ticket).

## Acceptance Criteria

- [ ] New test `tests/test_sections_file.py::test_sections_round_trip`, a property test with Hypothesis: for generated `SectionsInput` values (each text field `None` or non-empty multi-line text with no leading or trailing blank lines, including `###` headings and code fences holding `## ` lines; criteria and questions one-line, non-blank, with no surrounding whitespace and not starting with a list marker), `parse_sections_file(render_sections_file(value)) == value`.
- [ ] New test `tests/test_sections_file.py::test_parse_sections_file_refusals`, parametrised examples: text before the first section, an unknown section, a repeated section, `## History`, an empty section, and a non-item line under `## Acceptance Criteria` each raise `TaskError` naming the problem.

## History

- 2026-12-05T09:25:24Z witty-silver-jay → backlog
- 2026-12-05T09:25:24Z witty-silver-jay: changed notes
- 2026-12-05T09:25:51Z witty-silver-jay: replaced notes; changed title, description, acceptance criteria
- 2026-12-05T09:25:51Z witty-silver-jay backlog → planning
- 2026-12-05T09:25:53Z witty-silver-jay planning → cold-read
- 2026-12-05T09:27:05Z witty-silver-jay: changed title, description, acceptance criteria
- 2026-12-05T09:27:05Z witty-silver-jay cold-read → planning
- 2026-12-05T09:27:25Z witty-silver-jay planning → cold-read
- 2026-12-05T09:28:26Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T09:28:26Z witty-silver-jay cold-read → planning
- 2026-12-05T09:28:31Z witty-silver-jay planning → todo
- 2026-12-05T09:28:39Z witty-silver-jay: renumbered from TASK-XC2ZJK
