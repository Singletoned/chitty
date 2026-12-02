---
title: Add `make mutate` report of surviving mutants
status: done
labels:
  - epic:TASK-290
created: 2026-11-11
---

## Description

Add `make mutate`: an overnight mutation test of `main` over all of `src/chitty`, started by a person, that writes one Markdown report of surviving mutants for a planner. It sends no suggestions and creates no tickets.

### Tool

`mutmut` 3: pin `mutmut==3.9.0` in the `dev` group of `pyproject.toml` and run `uv lock`. It runs these `unittest.TestCase` tests under `pytest`, and `python -m mutmut` needs no install of the project. With 3.9.0:

- it copies sources and tests to `mutants/` and runs there; `mutmut run` exits non-zero when the unmutated suite fails;
- `mutmut results` prints `    <name>: <status>` for mutants not killed; `mutmut show <name>` prints `# <name>: <status>`, then a unified diff starting `--- <file>`.

Add `[tool.mutmut]` with `source_paths = ["src/chitty/"]`, `pytest_add_cli_args_test_selection = ["tests/"]`, and `also_copy` for the files tests read outside `src/` and `tests/`: at least `README.md`, `scripts/` and `node_modules/` (the pinned prettier). That gives about 12,000 mutants. Tests that run `chitty` in a subprocess import unmutated code, so some survivors are false; the planner judges.

### What to build

`scripts/mutate.py`, with:

- `Survivor`, a dataclass with `file`, `line`, `name`, `status` and `diff`.
- `format_report(survivors: list[Survivor]) -> str`, pure: per file, sorted, `## <file>`; under it, per survivor sorted by line then name, `### line <line>: <status>: <name>`, then the diff in a fenced block whose fence is longer than any backtick run in the diff. With no survivors, only `No surviving mutants.`
- `main()`: from the current Git repository, adds a detached worktree of `main` at `.worktrees/mutate-<UTC %Y%m%dT%H%M%SZ>` and runs `make install` there (it provides `node_modules/`). It then runs `sys.executable -m mutmut run` there and raises if it fails. It reads each mutant with status `survived` or `no tests` through `mutmut results` and `mutmut show`. `line` is the old-file number of the first `-` line: the hunk header's old start plus the lines before it in the hunk; raise if the diff has no `-` line. It writes the report to `tmp/mutate/<same UTC time>.md` under the starting directory and prints that path. It always removes the worktree with `git worktree remove --force`; any failure raises with a traceback after that.

Add `mutate` to `.PHONY` in `Makefile`: `mutate: ## mutation-test main in a temporary worktree; write a report to tmp/mutate/`, running `uv run python scripts/mutate.py`. Mention it in the Develop block of `README.md` and in `scripts/README.md`.

Tests go in `tests/test_mutate.py`, loading the script with `importlib` as `tests/test_test_timings.py` does. The subprocess tests build a temporary Git repository on branch `main` with: a `Makefile` whose `install` target appends `$(CURDIR)` to `../../install.log`; a `pyproject.toml` with only `[tool.mutmut]` (`source_paths = ["src/foo/"]`, `pytest_add_cli_args_test_selection = ["tests/"]`); `src/foo/__init__.py`; `src/foo/mod.py` with `def add(a, b): return a + b` on two lines; and `tests/test_mod.py`, a `unittest.TestCase` that calls `add(1, 2)` without checking the result. They run `[sys.executable, <absolute script path>]` in that repository.

Out of scope: running on a schedule, turning survivors into tickets, mutating only changed lines (TASK-594, dropped), and mutants in `chitty` subprocesses.

## Acceptance Criteria

- [x] Hypothesis property in `tests/test_mutate.py::FormatReportTest`: for 0 to 10 survivors with file names from a small set, any line numbers, names and statuses, and diffs of any text including backticks, `format_report` gives one `### ` line per survivor in the item format of the description, under the `## ` heading of its file, with its diff in the fenced block that follows exactly. With none, the output is `No surviving mutants.`. It fails against a stub that raises `NotImplementedError`.
- [x] Subprocess test in `tests/test_mutate.py::MutateScriptTest`: in the temporary repository the script exits 0 and prints the path of the only file in `tmp/mutate/`. The report lists `## src/foo/mod.py`, a `### line 2: survived:` heading and a diff that removes `return a + b`. `install.log` has one line, under `.worktrees/mutate-`, and `git worktree list` shows only the repository. It fails without `scripts/mutate.py`.
- [x] Subprocess test in `tests/test_mutate.py::MutateScriptTest`: when `tests/test_mod.py` fails unmutated (`self.fail()`), the script exits non-zero, writes nothing under `tmp/mutate/`, and `git worktree list` shows only the repository. It fails without `scripts/mutate.py`.

## Plan

Broaden the report property to generate unrestricted names and statuses, verify it against the formatter and a raising stub, then format, check and return for review.

## Notes

### 2026-12-02T01:17:13Z nimble-ebony-gannet

Validation: the format property fails against a NotImplementedError stub; the subprocess tests fail to collect without the script. The focused tests pass. Full make check found an unrelated stamped-section property failure for trailing whitespace; reported as a Chitty suggestion.

### 2026-12-02T11:24:33Z human

Unblocked: the stamped-note property failure was a wrong test expectation on main, fixed in c6b7279c1; branch rebased onto main.

### 2026-12-02T11:47:20Z zesty-zinc-adder

Review failed (tests): The format property restricts names and statuses to short strings over two small alphabets, rather than exercising arbitrary names and statuses as criterion 1 requires. Broaden those strategies and check the property still passes.
1: fail - `tests/test_mutate.py::FormatReportTest` uses `st.text(alphabet="abc012", max_size=10)` and `st.text(alphabet="xyz012", max_size=10)`, not any names and statuses. In a temporary merge-base worktree, the test with `format_report` replaced by a raising stub failed with `NotImplementedError`.
2: pass - `make check` passed, including the survivor subprocess test; in a temporary merge-base worktree, removing `scripts/mutate.py` made pytest fail collection with `FileNotFoundError`.
3: pass - `make check` passed, including the unmutated-failure subprocess test; in the same temporary worktree, removing `scripts/mutate.py` made pytest fail collection with `FileNotFoundError`.

### 2026-12-02T12:01:39Z quick-ebony-urchin

Reviewed: All criteria pass; the earlier restriction on generated names and statuses is resolved.
1: pass - make check passed; in a temporary merge-base worktree, pytest tests/test_mutate.py::FormatReportTest with format_report replaced by a raising stub failed with NotImplementedError.
2: pass - make check passed the survivor subprocess test; in the temporary merge-base worktree, pytest tests/test_mutate.py::MutateScriptTest without scripts/mutate.py failed collection with FileNotFoundError.
3: pass - make check passed the unmutated-failure subprocess test; the same missing-script check failed collection with FileNotFoundError.

## Summary

Broadened the report property to unrestricted names and statuses; the property passes and fails against a raising stub. make check passes.

## History

- 2026-11-11T16:18:27Z vivid-yellowhammer → backlog
- 2026-11-11T18:50:44Z vivid-yellowhammer: changed description
- 2026-11-16T10:28:59Z intrepid-coral-raven: changed description
- 2026-11-16T10:29:20Z intrepid-coral-raven: changed acceptance criteria
- 2026-12-01T16:40:43Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:45:14Z plan-loop: changed owner
- 2026-12-01T22:45:14Z plan-loop to-plan → planning
- 2026-12-01T22:52:32Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-01T22:52:32Z plan-loop planning → cold-read
- 2026-12-01T22:54:12Z plan-loop: changed description
- 2026-12-01T22:54:12Z plan-loop cold-read → planning
- 2026-12-01T22:54:17Z plan-loop planning → to-approve
- 2026-12-01T22:58:26Z human: changed owner
- 2026-12-01T22:58:26Z human to-approve → todo
- 2026-12-02T01:10:17Z nimble-ebony-gannet todo → doing
- 2026-12-02T01:12:34Z nimble-ebony-gannet: wrote the plan
- 2026-12-02T01:17:13Z nimble-ebony-gannet: changed notes, summary
- 2026-12-02T01:17:13Z nimble-ebony-gannet doing → blocked
- 2026-12-02T11:24:33Z human: changed notes
- 2026-12-02T11:24:33Z human blocked → review
- 2026-12-02T11:47:20Z zesty-zinc-adder: changed acceptance criteria, notes
- 2026-12-02T11:47:20Z zesty-zinc-adder review → doing
- 2026-12-02T11:50:46Z brisk-navy-zander: wrote the plan
- 2026-12-02T11:53:26Z brisk-navy-zander: changed summary
- 2026-12-02T11:55:35Z brisk-navy-zander doing → review
- 2026-12-02T12:01:39Z quick-ebony-urchin: changed notes; ticked acceptance criteria
- 2026-12-02T12:01:39Z quick-ebony-urchin review → done
