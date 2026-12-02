---
title: Keep `--ac`/`--ac-file` in command-line order
status: todo
labels:
  - bug
created: 2026-12-02
---

## Description

`chitty add` and `chitty edit` store every `--ac` criterion before every `--ac-file` criterion, whatever order they were given in. So `chitty edit TASK-454 --ac-file tmp/ac1.md --ac 'make check passes.'` numbered the inline criterion 1 and the file criterion 2. The person then ran `--set-ac 2` and overwrote the wrong criterion.

Make both commands add criteria in the order the options appear on the command line, counting `--ac` and `--ac-file` together. `--ac -` (stdin) keeps its place in that order too.

Where: `add` and `edit` in `src/chitty/cli.py` build the list as `(*ac values, *ac_file reads)`, so the order is lost. Click's parser returns an order list to `Command.parse_args` with one `Option` object per use (checked on Click 8.5). Record it (for example on `ctx.meta`) in a small `click.Command` subclass, given to `add` and `edit` with `cls=` on their decorators, and merge the two tuples with one helper used by both. Map options by `.name`: it is `criteria` in `add` and `ac` in `edit`. Do not re-parse `sys.argv`. Leave `_check_stdin_files` as it is.

The mixed call in `tests/test_property_text_files.py::TestTextFiles::test_ac_file_repeatable_and_stdin_conflicts` asserts the old order (inline first). Update its expected list.

Out of scope: MCP (`ac` there is a single list), `--set-ac`, `--rm-ac`, and the stdin conflict checks.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_property_text_files.py::TestTextFiles::test_ac_and_ac_file_keep_command_line_order`: for a random interleaving of `--ac` values and `--ac-file` files (any mix and count, including none of one kind), on both `chitty add` and `chitty edit`, `chitty show --json` lists the new criteria in command-line order. It fails before the change.
- [ ] `tests/test_property_text_files.py::TestTextFiles::test_ac_file_repeatable_and_stdin_conflicts` expects `["file one", "inline one", "file two", "inline two"]` for its mixed call and passes.

## History

- 2026-12-02T15:48:20Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:21Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:29Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:32Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:04:26Z plan-loop: changed owner
- 2026-12-02T20:04:26Z plan-loop to-plan → planning
- 2026-12-02T20:05:20Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T20:05:20Z plan-loop planning → cold-read
- 2026-12-02T20:06:00Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-02T20:06:00Z plan-loop cold-read → to-approve
- 2026-12-02T20:40:43Z human: changed owner
- 2026-12-02T20:40:43Z human to-approve → todo
