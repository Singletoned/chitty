# Task file

```markdown
---
title: Add search to the task list
status: todo
labels:
  - search
  - cli
  - owner:ed
priority: medium
depends_on:
  - TASK-7
  - HUMAN-1
created: 2026-10-23
---

## Description

Free markdown.

## Acceptance Criteria

- [ ] `chitty list --search` matches title and body
- [x] Matching is case-insensitive

## Plan

Free markdown, written by the agent before implementing.

## Notes

Free markdown. Append-only by convention except `chitty edit --set-notes` and
`--set-notes-file`, which replace the section (`''` removes it). Replacement
cannot be combined with append-note options and is forbidden during review.

## History

- 2026-10-23 → todo
- 2026-10-28T14:03:05Z lively-otter todo → doing
```

## Frontmatter

Strict: unknown keys are an error.

| key          | type                | required | notes                                   |
| ------------ | ------------------- | -------- | --------------------------------------- |
| `title`      | string              | yes      | non-empty, one line                     |
| `status`     | see below           | yes      |                                         |
| `labels`     | list[string]        | no       | absent means `[]`; input `+name` or `#name` stores `name`, `@name` stores `owner:name`; stored labels and owner names cannot start with `+`, `#` or `@` |
| `priority`   | any non-empty name | no       | absent means unset; configured names are checked on write and by `chitty check` (TASK-10038) |
| `difficulty` | `low\|medium\|high` | no       | absent means unset |
| `depends_on` | list[ID]            | no       | local ticket IDs or cross-project request IDs |
| `created`    | date                | yes      | ISO 8601, set once                      |
| `moved_from` | ID                  | no       | set by `move`: the ID in the old context |
| `provisional` | `true`              | no       | marks a provisional ID for renumbering |

- Statuses: `backlog` (needs refining), `to-plan` (waiting for a planner),
  `planning` (a planner has it) and `cold-read` (being written), `to-approve` (awaiting human approval), `todo`, `doing`, `error` (recoverable automation failure),
  `blocked` (needs a human or external prerequisite), `review`, `done`,
  `dropped` (will not be done).
- An `owner:<name>` label reserves `todo` and `doing` tickets for that agent: see
  [Next action and runner](next-action-and-runner.md). `chitty run --ticket ID`
  ignores non-human owners. `show` and plain `list` display this label as
  `@name`, keywords as `+name`, and other key-value labels unchanged. Terminal
  `list` hides owners and uses glyphs for recognised labels.
- No `updated` field: Git has it, and the field would conflict on every merge.
- YAML scalars all load as strings, so `status: on`
  is an unknown status, not `True`.
- Written free text (`title`, `labels`) is quoted when YAML 1.1 or 1.2
  would read it as a non-string (`"no"`, `"2026-10-23"`, `"1e3"`). `created` is
  written unquoted.

## Body

- Sections are `##` headings: `Description`, `Acceptance Criteria`, `Questions`,
  `Plan`, `Notes`, `Summary`, `History`. Any other `##`, any `#`, or text before the
  first `##` is an error. Use `###` and below inside a section.
- Fence-aware: `##` in a code block is not a heading.
- `Description` is required and non-empty.
- `Acceptance Criteria` is a flat task list only. Items start `- [ ]`, `- [x]`
  or `- [X]` at column 0 and may continue on indented lines. Blank lines
  between items are allowed; anything else is an error. Items are numbered by
  position in the CLI, never in the text. The tool writes `- [x]`.
- `Questions` is a flat task list. Items may continue on immediately following
  indented lines; blank lines separate items but cannot precede continuations.
  An indented paragraph after a blank line is the answer.
- Everything else is free Markdown.

## History

Tool-written, always last. Each deliberate change appends one line:

- create (`add`, `suggest`, inbox pull): `- <UTC time> actor → status`;
- status change, archive, restore: `- <UTC time> actor old → new`;
- any other edit that changes something: `- <UTC time> actor: action; action`,
  for example `changed priority, notes; wrote the plan; ticked acceptance
  criteria`. Review independence reads `wrote the plan` and `ticked
  acceptance criteria` from these;
- import: the source's creation line, which may be date-only, then
  `- <UTC time> actor: imported task`.

Not recorded: no-op edits, `chitty fix` repairs, reference rewrites in other
tickets, and `delete` (which removes the file). Date-only lines stay valid.

## Supported formatters

The round trip is tested, and claimed, only for:

- `prettier`, default settings and `proseWrap: always`;
- `mdformat` with `mdformat-gfm` and `mdformat-frontmatter` (plain mdformat
  turns `---` into a heading and escapes `[ ]`).

Notes:

- Both are pinned. If either is missing the tests fail; they never skip.
- "Survives" means the file parses to the same task. Byte-identical output is
  claimed only for ordinary content: `mdformat-frontmatter` writes YAML 1.2
  and drops the tool's 1.1 quotes, and mdformat renumbers ordered lists.

## Writing

A patch over the original text, never parse-then-dump:

- Frontmatter: one span per top-level key, with its indented lines and the
  comments and blank lines above it. Changed keys are replaced, new keys
  appended in table order, removed keys deleted. Every other byte stays.
- Body: one span per `##` section. Only changed sections are rewritten; new
  ones go in the order above.
- Criteria are patched per item, so wrapping survives: `--check`/`--uncheck`
  change the bracket, `--rm-ac` deletes the item, `--set-ac` replaces it in
  place preserving its marker (unless `--check` or `--uncheck` changes it in
  the same edit), `--ac` appends.
  Checkbox prefixes in new criterion text are kept as text and produce a warning.
- Lists are written block style. Flow style is read and left alone unless that
  key changes.
- Unchanged content is not written.
- `--note TEXT` appends to `## Notes` under a `### <UTC timestamp> <actor>`
  heading, one entry per call. `--rm-note REFERENCE` removes matching entries;
  it is repeatable, runs before appending, cannot accompany `--set-notes`, and
  is forbidden during review. Repeated adjacent references join; a non-adjacent
  duplicate or a note containing a reference heading is refused. `--note-file F`
  reads from a UTF-8 file. Long-text file options on `add`, `edit` and `suggest`
  accept `-` for stdin, one per command.
- Criterion and question numbers in one `edit` refer to the list before it.
  `show` prints them. `--question` appends a question and `--answer N TEXT`
  ticks and answers an existing question; both are repeatable.
