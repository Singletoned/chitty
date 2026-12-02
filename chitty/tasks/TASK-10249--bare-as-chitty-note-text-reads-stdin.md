---
title: Bare `-` as `chitty note` TEXT reads stdin
status: todo
labels:
  - bug
created: 2026-12-02
---

## Description

### Why

On 2026-11-30 an agent ran `printf text | chitty note TASK-262 -` on 8 tickets. Each one got a note reading only `-`, with exit 0 and no warning. The agent was following the documented convention: `docs/plan/cli.md` says a bare `-` reads stdin, and `chitty add --note -` and `chitty edit ID --note -` already work that way. Only `chitty note`'s positional TEXT takes `-` literally.

TASK-688 kept the literal `-` on purpose, so that no existing call changed meaning. That reason no longer holds: the literal reading has caused real damage, and nobody needs a note that is just `-`.

### Change

- `src/chitty/cli.py`, `note`: after the existing "give TEXT or --file" checks, if `text == "-"`, read the text from `sys.stdin`, the same way `--file -` does, including for empty stdin. Running the checks first means `chitty note ID - --file x` still fails with "give TEXT or --file, not both". Add "TEXT `-` reads stdin." to the command docstring.
- `docs/plan/cli.md`, the bullet at lines 31–32: say that `note`'s positional TEXT also takes a bare `-` for stdin.

### Out of scope

The MCP `note` tool (it has no stdin), `add` and `edit`, and the `AGENTS.md` wording.

## Acceptance Criteria

- [ ] In `tests/test_property_text_files.py`, `TestTextFiles.test_note_text_file_and_stdin` gains a fourth mode, `chitty note ID -` with the text on stdin, and shows that for any text drawn from `TEXT` it leaves the same Notes as the other three modes. It fails without the change.
- [ ] `TestTextFiles.test_note_dash_is_literal` in `tests/test_property_text_files.py` is removed, since it pins the old behaviour. Regression tests: `tests/test_cli.py::TestEdit::test_note_requires_exactly_one_text_source` and `tests/test_cli.py::TestEdit::test_note_appends_a_note` still pass.

## History

- 2026-12-02T15:48:34Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:34Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:58Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:50Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:18:07Z plan-loop: changed owner
- 2026-12-02T20:18:07Z plan-loop to-plan → planning
- 2026-12-02T20:19:02Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T20:19:08Z plan-loop planning → cold-read
- 2026-12-02T20:19:49Z plan-loop: changed description
- 2026-12-02T20:19:49Z plan-loop cold-read → planning
- 2026-12-02T20:19:51Z plan-loop planning → to-approve
- 2026-12-02T22:40:00Z human: changed owner
- 2026-12-02T22:40:00Z human to-approve → todo
