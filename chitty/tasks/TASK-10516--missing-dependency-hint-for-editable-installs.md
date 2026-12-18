---
title: Missing-dependency hint for editable installs
status: done
priority: medium
created: 2026-12-16
moved_from: TASK-QCG6M3
---

## Description

An editable install (`uv pip install -e <checkout>`) runs the checkout's newest code but keeps the dependencies installed when it was made. When Chitty adds or raises a dependency (such as `tomlkit`), every `chitty` command in that environment fails on import with a bare `ModuleNotFoundError` traceback. This happened in echonomicon on 2026-12-12.

Change: when importing `chitty.cli` at startup fails on a module outside the `chitty` package and Chitty is an editable install, the traceback stays and ends with a line naming the missing module, saying the installed dependencies are older than the source, and giving a reinstall command with the source directory.

- The console script in `pyproject.toml` (`[project.scripts]`, now `chitty.cli:main`) must point at code that imports only the standard library before it imports `chitty.cli`, because `cli.py` imports `click` and other dependencies at the top. The command name stays `chitty`.
- Detect editable installs and find the source directory from the distribution's `direct_url.json`, as `_is_editable_install` in `src/chitty/upgrade.py` does (it cannot be imported as is, since `upgrade.py` imports dependencies).
- Keep the logic that decides whether to add the hint, and its text, in a pure function tests can call directly.
- Only the import of `chitty.cli` is covered, not imports made while a command runs (such as `chitty mcp` importing the optional `mcp` package). Any `ImportError` there whose module is outside `chitty` counts, so a dependency too old for a new `from x import y` is covered too.
- Unchanged: a non-editable install, or an import failure of a `chitty` module (a bug, not stale dependencies), shows the original traceback with no hint. The command still exits non-zero.

Accepted limit: an existing editable install keeps its old console script, so it gets the hint only after its next reinstall.

Out of scope: limiting Chitty to standard-library dependencies (rejected: it would mean replacing `click`, `pydantic`, `pyyaml` and others); a missing `mcp` extra; `python -m chitty`; reinstalling automatically.

## Acceptance Criteria

- [x] A Hypothesis property test in a new `tests/test_import_hint.py` calls the pure function with an `ImportError` (both `ModuleNotFoundError` and a plain `ImportError` as from `from x import y`) and a `direct_url.json` text. For any module outside the `chitty` package and any editable `file:` URL, including percent-encoded spaces and shell characters, the hint names the module and holds a reinstall command that `shlex.split` turns back into the decoded source directory as one argument. For a `chitty` or `chitty.*` module, or a `direct_url.json` that is missing or not editable, there is no hint.
- [x] A test in `tests/test_import_hint.py` finds the `chitty` console script's entry point from the installed package metadata (not a hard-coded name) and runs it in a subprocess where importing `click` fails: it exits non-zero with stderr holding the traceback and the hint line. Run the same way with a `chitty` module failing to import instead, stderr holds the traceback and no hint. The test environment's own Chitty is an editable install, so its real `direct_url.json` can serve.

## Plan

Add a standard-library startup entry point and pure editable-install hint formatter, then exercise URL quoting and real subprocess import failures; verify checks and tests.

## Notes

### 2026-12-16T20:55:01Z golden-white-urchin

Suggestion origin: echonomicon

### 2026-12-18T01:28:46Z honest-dusky-falcon

The new test failed before the fix during collection because chitty.import_hint did not exist; after implementation all 15 cases passed. Decided: use uv pip install -e for the hint, because the ticket describes editable installs using uv.

### 2026-12-18T01:39:42Z open-violet-toad

Reviewed:
1: pass - tests/test_import_hint.py property and exclusions pass; on the merge base, pytest -q tests/test_import_hint.py fails during collection with ModuleNotFoundError: No module named 'chitty.import_hint'.
2: pass - pytest -q tests/test_import_hint.py passes both subprocess cases; on the merge base with the new helper copied only to allow collection, pytest -q tests/test_import_hint.py::test_console_entrypoint_import_failure fails for click because stderr has no Reinstall line (1 failed, 1 passed). make check and make test pass (2126 tests).

## Summary

Added a standard-library console entry point that appends an editable-install dependency hint to import tracebacks, with quoted source paths. Property and subprocess tests cover external and internal failures. make check and make test passed (2124 tests).

## History

- 2026-12-16T20:55:00Z golden-white-urchin → backlog
- 2026-12-16T20:55:01Z golden-white-urchin: changed notes
- 2026-12-16T20:59:18Z golden-white-urchin: changed priority
- 2026-12-16T20:59:18Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QCG6M3
- 2026-12-17T12:11:41Z plan-loop: changed owner
- 2026-12-17T12:11:41Z plan-loop to-plan → planning
- 2026-12-17T12:43:07Z plan-loop: changed title, description, acceptance criteria
- 2026-12-17T12:43:12Z plan-loop planning → cold-read
- 2026-12-17T12:43:36Z plan-loop: cold read
- 2026-12-17T12:43:39Z plan-loop cold-read → planning
- 2026-12-17T12:43:51Z plan-loop: changed acceptance criteria
- 2026-12-17T12:43:55Z plan-loop planning → cold-read
- 2026-12-17T12:44:42Z plan-loop: cold read
- 2026-12-17T12:44:45Z plan-loop cold-read → planning
- 2026-12-17T12:44:54Z plan-loop: changed description
- 2026-12-17T12:44:57Z plan-loop planning → cold-read
- 2026-12-17T12:45:37Z plan-loop: cold read
- 2026-12-17T12:45:40Z plan-loop cold-read → planning
- 2026-12-17T12:45:50Z plan-loop: changed acceptance criteria
- 2026-12-17T12:45:54Z plan-loop planning → cold-read
- 2026-12-17T12:46:24Z plan-loop: cold read
- 2026-12-17T12:46:26Z plan-loop cold-read → planning
- 2026-12-17T12:46:34Z plan-loop: changed description
- 2026-12-17T12:46:34Z plan-loop planning → to-approve
- 2026-12-17T12:47:06Z plan-loop: changed owner
- 2026-12-17T23:08:51Z human to-approve → todo
- 2026-12-18T01:16:21Z honest-dusky-falcon todo → doing
- 2026-12-18T01:20:44Z honest-dusky-falcon: ran work with agent_command
- 2026-12-18T01:21:05Z honest-dusky-falcon: wrote the plan
- 2026-12-18T01:28:46Z honest-dusky-falcon: changed owner, notes, summary
- 2026-12-18T01:28:46Z honest-dusky-falcon doing → review
- 2026-12-18T01:34:35Z open-violet-toad: ran review with agent_command
- 2026-12-18T01:39:42Z open-violet-toad: changed notes; ticked acceptance criteria
- 2026-12-18T01:39:42Z open-violet-toad review → done
