---
title: Let agents withdraw a suggestion they posted
status: done
created: 2026-11-24
---

## Description

`chitty suggest` writes `suggestion-<hex>.md` into a project's machine-local inbox, but there is no command to withdraw a waiting suggestion when a session changes direction.

Changes:

1. `src/chitty/config.py`:
   - Extract a non-mutating `check_project_owner(project: str, root: Path) -> None` sharing the ownership check in `register_project` (lines 448–461): if `inbox_path(project) / "repo"` records a live directory that is neither `root.resolve()` nor `_same_git_repository`, raise the same `ChittyError`, without creating directories or writing `repo`.
2. `src/chitty/inbox.py`:
   - Add pure helpers `suggestion_id(path: Path) -> str` (`path.stem.removeprefix("suggestion-")`) and `parse_suggestion_id(value: str) -> str` (strips optional `"suggestion-"` prefix and `".md"` suffix, requires `re.fullmatch(r"[0-9a-f]{32}", parsed)` matching `uuid4().hex`, else raises `ChittyError(f"invalid suggestion ID {value!r}")`).
   - Add `"id": suggestion_id(path)` in `_read_suggestion(path)` so `chitty inbox --json` and MCP `inbox` expose each waiting suggestion's ID.
   - Add `withdraw(project: str, raw_id: str) -> Path`: resolve `project` via `registered_projects()`, or via `_is_project_path` (`load_repo_config` + `check_project_owner`, never creating an inbox; unknown projects raise `ChittyError`). Validate `raw_id` with `parse_suggestion_id`, atomically remove `inbox_path(project) / f"suggestion-{parsed}.md"` with `path.unlink()`, and map `FileNotFoundError` to `ChittyError(f"no waiting suggestion {parsed!r} in project {project!r}")` (leaving `.processing` files untouched).
3. `src/chitty/cli.py` (`suggest`, `inbox`):
   - Public output change (no internal callers parse it): `chitty suggest` prints `f"{suggestion_id(path)}  {path}"`; `chitty inbox` prints `f"{suggestion['id']}  {suggestion['origin']}  {suggestion['created']}  {suggestion['title']}"`.
   - Make `TITLE` optional and add `--withdraw ID` on `chitty suggest`. Before `_stdin_text`/`_text` (so `--withdraw ID -d -` never blocks on stdin), if `withdraw_id is not None`, reject when any of `title`, `description`, `description_file`, `task` is not `None` or `create` is true (`click.UsageError`), call `withdraw`, and print `f"withdrew {suggestion_id(path)} {path}"`. Otherwise require `title is not None`.
4. `src/chitty/mcp.py` (`suggest`):
   - Mirror the CLI (`title: str | None = None`, `withdraw: str | None = None`), checking presence with `is not None` (and `bool(create)`), raising `ChittyError` on invalid combinations or missing both, and returning the same strings.

Tests:

- `tests/test_property_inbox.py`: Hypothesis tests for `parse_suggestion_id` (32-hex IDs with/without `suggestion-` and `.md` vs invalid/empty/path-traversal/non-hex strings) and `suggest` + `withdraw` + `pull` subset isolation (including double-withdraw refusal).
- `tests/test_inbox.py`, `tests/test_cli.py`, `tests/test_mcp.py`: ID output in `suggest`/`inbox`, CLI `--withdraw` and MCP `withdraw`, option-combination refusals (including `-d ""` and `-d -` without reading stdin), path-lookup boundary cases (conflicting live owner refused, stale deleted owner allowed without mutating `repo`, unregistered path reports no waiting suggestion without creating an inbox), and `claim()` vs `withdraw()` leaving `.processing` untouched.

Out of scope: withdrawing pulled backlog tickets, editing waiting suggestions, and pruning stale registrations (`TASK-10073`).

## Acceptance Criteria

- [x] `tests/test_property_inbox.py` has Hypothesis property tests for `parse_suggestion_id` and `suggest`/`withdraw`/`pull` subset isolation, failing before the change and passing after it
- [x] `tests/test_inbox.py`, `tests/test_cli.py`, and `tests/test_mcp.py` verify ID output in `suggest`/`inbox`, CLI `--withdraw` and MCP `withdraw`, option-combination refusals (including `-d ""` and `-d -` without stdin), conflicting-owner path lookup refusal without creating an inbox, and `claim()` vs `withdraw()` on `.processing`; new tests fail before the change and pass after it
- [x] Regression tests: existing inbox, CLI, and MCP tests and `make check` pass

## Plan

Extract non-mutating ownership validation, add validated inbox withdrawal and IDs, then expose both interfaces with focused property and boundary tests. Verify new tests fail before implementation, format, run make check, and hand off for review.

## Notes

Decided: --withdraw combined with --observation -> reject, because withdrawal applies only to suggestions and silently ignoring the flag would mislead users. Baseline: new property, inbox, CLI and MCP tests all fail on the unfixed implementation.

Reviewed: implementation and complete diff checked.
1: pass - property tests pass in make check; on merge-base with branch tests applied, all three fail with missing parse_suggestion_id or withdraw.
2: pass - CLI, MCP and inbox tests pass in make check; on merge-base with branch tests applied, all three fail with missing withdraw or missing ID output. Boundary, option and claim cases inspected.
3: pass - make check: 1390 passed, 745 subtests passed; ruff and pyright clean.

## Summary

Added suggestion IDs and withdrawal via CLI and MCP, with non-mutating project ownership checks and property and boundary tests. New tests failed before implementation; make check passed (1390 tests).

## History

- 2026-11-24T22:21:46Z zesty-coral-newt → backlog
- 2026-11-24T22:21:47Z zesty-coral-newt: changed notes
- 2026-11-27T12:11:42Z eager-bronze-dormouse backlog → planning
- 2026-11-27T12:14:00Z eager-bronze-dormouse: changed description, acceptance criteria
- 2026-11-27T12:14:00Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T12:16:35Z eager-bronze-dormouse: replaced notes; changed description, acceptance criteria
- 2026-11-27T12:16:35Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T12:16:42Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T12:20:40Z eager-bronze-dormouse: changed description
- 2026-11-27T12:20:40Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T12:23:51Z eager-bronze-dormouse planning → todo
- 2026-11-28T00:25:40Z friendly-fawn-yellowhammer todo → doing
- 2026-11-28T00:27:36Z friendly-fawn-yellowhammer: wrote the plan
- 2026-11-28T00:28:32Z friendly-fawn-yellowhammer: changed notes
- 2026-11-28T00:33:01Z friendly-fawn-yellowhammer: changed summary
- 2026-11-28T00:34:42Z friendly-fawn-yellowhammer doing → review
- 2026-11-28T00:39:46Z lively-khaki-marten: changed notes; ticked acceptance criteria
- 2026-11-28T00:39:46Z lively-khaki-marten review → done
