---
title: 'Label input: `#keyword` and `@owner`'
status: done
labels:
  - epic:owner-labels
created: 2026-12-08
moved_from: TASK-AKVE6K
---

## Description

Let people type labels in the form they find natural: `#untestable` for a keyword and `@human` for an owner, as well as the stored forms. Files keep plain strings (`untestable`, `owner:human`), because YAML reads a bare `#` as a comment.

- Add a pure function `parse_label(text) -> str` in `src/chitty/model.py`: `#name` gives `name`, `@name` gives `owner:name`, anything else is returned unchanged. It raises an error naming the input when the name after `#` or `@` is empty or itself starts with `#` or `@` (so `#`, `@`, `##x` and `#@x` are refused).
- Apply it once per entry point, before anything reads the labels, then drop duplicates keeping the first (so `x` and `#x` together give one `x`):
  - in `Repo._edit_stored` (`store.py`), to `edit.add_labels` and `edit.rm_labels` at the top, before the label-owner lookup near `store.py:1624`;
  - in `new_task` (`model.py:898`), which `Repo.add` and `import_backlog.py` both use. `new_task` now calls `with_owner` only when `fields["owner"]` is not `None`, so an `@human` label survives `chitty add` without `--owner` (CLI and MCP always pass the `owner` key). An explicit owner that differs from a label owner is refused;
  - to the `labels` filter in the `list` commands of `cli.py` and `mcp.py`, before any ticket is read (and before the `--queue` branch at `cli.py:773`, which keeps ignoring labels), so a bad filter fails even when nothing matches.
- The `labels` validator in `Frontmatter` (`model.py:303`) refuses a stored label that is empty or starts with `#` or `@`, and an owner (`owner:` value) that starts with `#` or `@`. No ticket here has one.
- Update the `labels` row in `docs/plan/task-file.md`.

Out of scope: display (the other ticket), `--json` output, the web review page, and the `--owner` options.

## Acceptance Criteria

- [ ] A Hypothesis property test `tests/test_label_syntax.py::test_parse_label`: for any name not empty and not starting with `#` or `@`, `parse_label("#" + name) == name` and `parse_label("@" + name) == "owner:" + name`; for any empty or `#`/`@`-prefixed name, both short forms fail with an error naming the input; applying `parse_label` to its own result gives the same result; and adding a ticket (without `--owner`) with any label inputs whose parsed forms are valid together stores those parsed forms, duplicates removed, in first-occurrence order.
- [ ] `tests/test_label_syntax.py::test_label_short_forms`: `chitty add -l '#x' -l '@human'` (no `--owner`) saves labels `x` and `owner:human`, and so does the MCP add tool; `chitty list -l '#x'`, `chitty list -l '@human'` and the MCP list tool with `#x` find the ticket; `chitty edit --add-label '#z'` adds `z` and `--rm-label '#x'` removes `x`; with `[label_owners.z]` `work = "agy"`, a ticket in `backlog` edited with `-s todo --add-label '#z'` gets owner `agy`.
- [ ] `tests/test_label_syntax.py::test_label_short_form_refusals`: `chitty add -l '@a' --owner b` fails; `chitty list -l '#'` fails in a repository with no tickets, and so does the MCP list tool; `chitty edit --add-label '#@x'` fails naming `#@x`; files written by hand with the label `'#x'`, `'@x'`, `''`, `'owner:#x'` or `'owner:@x'` each make `chitty check` fail naming the ticket.

## Plan

Expand the label property generator to draw independent valid keywords and an optional arbitrary owner, with aliases and duplicates in arbitrary order; run the focused and full checks, then hand off for review.

## Notes

### 2026-12-08T10:55:44Z intrepid-teal-puffin

Before implementation, all three new label syntax tests failed: the parser was missing, short forms were stored literally, and invalid list filters succeeded. Existing formatter and owner properties were updated for the new stored-label constraints.

### 2026-12-08T11:04:26Z youthful-yellow-wren

Review failed (tests): The generated add inputs do not cover arbitrary valid label combinations.
1: fail - `label_inputs` chooses one keyword name and repeats only that name, its short form, and the fixed owner human. Generate independent valid label inputs, including different keyword and owner names where their parsed forms are valid together, so ordering and deduplication are exercised across arbitrary combinations. On the merge base, `python -m pytest -q tests/test_label_syntax.py` failed because `parse_label` was missing; the branch test passes.
2: pass - `make test` passed; on the merge base the test failed because labels remained `['#x', '@human']`.
3: pass - `make test` passed; on the merge base the test failed because `list -l '#'` exited 0. `make check` passed.

### 2026-12-08T11:19:24Z able-navy-dormouse

Reviewed: implementation and complete diff checked; make check and make test passed (1823 tests).
1: pass - property exercises independent keywords, owner aliases, duplicates and order; on the merge base, python -m pytest -q tests/test_label_syntax.py failed with missing parse_label.
2: pass - make test passed; the same test on the merge base failed because labels stayed ['#x', '@human'].
3: pass - make test passed; the same test on the merge base failed because list -l '#' exited 0.

## Summary

Expanded the label property generator to cover independent keywords, arbitrary owners, aliases and duplicates in varying order. Focused tests, make check and make test pass; the earlier handoff records failures against the unfixed implementation.

## History

- 2026-12-08T09:33:05Z sunny-quartz-dormouse → planning
- 2026-12-08T09:33:11Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:33:42Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:33:44Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:34:09Z sunny-quartz-dormouse: changed description, acceptance criteria
- 2026-12-08T09:34:16Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:35:02Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:35:04Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:35:19Z sunny-quartz-dormouse: changed description
- 2026-12-08T09:35:30Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:36:00Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:36:02Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:36:24Z sunny-quartz-dormouse: changed title, description, acceptance criteria
- 2026-12-08T09:36:47Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:37:21Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:37:23Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:37:31Z sunny-quartz-dormouse: changed description, acceptance criteria
- 2026-12-08T09:37:33Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:38:02Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:38:04Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:38:13Z sunny-quartz-dormouse: changed acceptance criteria
- 2026-12-08T09:39:18Z sunny-quartz-dormouse: changed description
- 2026-12-08T09:40:06Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:40:37Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:40:40Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:40:50Z sunny-quartz-dormouse: changed acceptance criteria
- 2026-12-08T09:40:56Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:41:31Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:41:36Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:41:45Z sunny-quartz-dormouse: changed description
- 2026-12-08T09:41:49Z sunny-quartz-dormouse planning → todo
- 2026-12-08T09:41:58Z sunny-quartz-dormouse: renumbered from TASK-AKVE6K
- 2026-12-08T10:46:06Z intrepid-teal-puffin todo → doing
- 2026-12-08T10:48:28Z intrepid-teal-puffin: ran work with agent_command
- 2026-12-08T10:48:43Z intrepid-teal-puffin: wrote the plan
- 2026-12-08T10:55:44Z intrepid-teal-puffin: changed notes, summary
- 2026-12-08T10:58:00Z intrepid-teal-puffin: changed owner
- 2026-12-08T10:58:00Z intrepid-teal-puffin doing → review
- 2026-12-08T11:01:21Z youthful-yellow-wren: ran review with agent_command
- 2026-12-08T11:04:26Z youthful-yellow-wren: changed acceptance criteria, notes
- 2026-12-08T11:04:26Z youthful-yellow-wren review → doing
- 2026-12-08T11:07:46Z upbeat-quartz-marten: ran work with agent_command
- 2026-12-08T11:08:08Z upbeat-quartz-marten: wrote the plan
- 2026-12-08T11:10:44Z upbeat-quartz-marten: changed summary
- 2026-12-08T11:12:52Z upbeat-quartz-marten: changed owner
- 2026-12-08T11:12:52Z upbeat-quartz-marten doing → review
- 2026-12-08T11:16:07Z able-navy-dormouse: ran review with agent_command
- 2026-12-08T11:19:24Z able-navy-dormouse: changed notes
- 2026-12-08T11:19:24Z able-navy-dormouse review → done
