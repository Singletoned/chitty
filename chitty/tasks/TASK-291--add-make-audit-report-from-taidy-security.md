---
title: Add `make audit` report from `taidy security`
status: dropped
labels:
  - epic:TASK-290
created: 2026-11-11
---

## Description

Add `make audit`. It runs `taidy security --json .` in the current checkout and writes the findings to a Markdown report that a planner reads. It sends no suggestions and creates no tickets.

### Input contract

Set by taidy `TASK-15` (not yet released; the tests use a fake `taidy`):

- stdout is `{"findings": [...], "errors": [...]}`.
- A finding has `tool`, `rule`, `file`, `line` (an integer or `null`) and `message`. An error (a file a scanner could not scan) has `tool`, `file` and `message`.
- taidy exits 0 when the scanners ran, found or not, and non-zero with a message on stderr when it fails.

### What to build

`scripts/audit.py`, with:

- `format_report(data: dict) -> str`, pure. First replace every line-break character (each one `str.splitlines` splits on) in `tool`, `rule`, `file` and `message` with a space. Then write, with blank lines allowed between parts:
  - per tool, sorted: `## <tool>`; under it, per file, sorted by flattened name: `### <file>`; under that, per finding in input order: `- line <line>: <rule> <message>` (`line ?` when `null`; empty fields stay empty);
  - if there are errors: `## Could not scan`, then `- <file>: <tool>: <message>` per error;
  - with no findings and no errors, only `No findings.`
- `main()`: runs `taidy security --json .`. If taidy exits non-zero, print its stderr and exit with its code, writing nothing. Otherwise write the report to `tmp/audit/<UTC %Y%m%dT%H%M%SZ>.md` under the current directory and print that path. A missing key, invalid JSON or missing `taidy` raises with a traceback; add no handling.

Add `audit` to `.PHONY` in `Makefile`: `audit: ## run taidy security scanners; write a report to tmp/audit/`, running `uv run python scripts/audit.py`. Mention it in the Develop block of `README.md` and in `scripts/README.md`.

Tests go in `tests/test_audit.py`, loading the script with `importlib` as `tests/test_test_timings.py` does. Subprocess tests write an executable `#!/bin/sh` fake `taidy` into a temporary directory. It appends `$@` to a file there and prints its output with a heredoc. They run `[sys.executable, <absolute script path>]` with that directory as the working directory and a copy of `os.environ` with the directory first on `PATH`.

Out of scope: turning findings into tickets, changes to taidy, and mutation testing (`TASK-295`).

## Acceptance Criteria

- [ ] Hypothesis property in `tests/test_audit.py::FormatReportTest`: for 0 to 20 findings and 0 to 5 errors, with `tool` drawn from `bandit`, `pip-audit`, `npm-audit` and `trivy`, other text fields drawn from any text including empty strings and line-break characters, and `line` sometimes `null`, `format_report` gives one `- ` line per finding and per error, each exactly in the item format of the description. The nearest `## ` and `### ` lines above a finding are its tool and flattened file; errors come after `## Could not scan`. With no findings and no errors, the output is `No findings.`. It fails against a stub that raises `NotImplementedError`.
- [ ] Subprocess test in `tests/test_audit.py::AuditScriptTest`: a fake `taidy` prints a report with one bandit finding. The script exits 0, the fake was called with `security --json .`, and exactly one file in `tmp/audit/` was written. Its path is printed, and it lists the finding under `## bandit` and the file's `###` heading. It fails without `scripts/audit.py`.
- [ ] Subprocess test in `tests/test_audit.py::AuditScriptTest`: a fake `taidy` that prints `boom` to stderr and exits 1 makes the script exit 1 with `boom` on stderr, and `tmp/audit/` does not exist. It fails without `scripts/audit.py`.

## Summary

Backlog triage 2026-12-11, agreed with the person: its parent `TASK-290` (occasional audits) was dropped, and it waits on an unreleased taidy change.

## History

- 2026-11-11T16:18:23Z vivid-yellowhammer → backlog
- 2026-11-11T18:59:32Z vivid-yellowhammer: changed title, description, acceptance criteria
- 2026-11-16T10:29:01Z intrepid-coral-raven: changed description
- 2026-11-16T10:29:21Z intrepid-coral-raven: changed title, acceptance criteria
- 2026-11-22T13:18:51Z friendly-jade-stoat: changed notes
- 2026-12-01T16:40:41Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:33:14Z plan-loop: changed owner
- 2026-12-01T22:33:14Z plan-loop to-plan → planning
- 2026-12-01T22:33:22Z plan-loop: changed owner
- 2026-12-01T22:33:22Z plan-loop planning → to-plan
- 2026-12-01T22:41:56Z plan-loop: changed owner
- 2026-12-01T22:41:56Z plan-loop to-plan → planning
- 2026-12-01T22:43:06Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-01T22:43:06Z plan-loop planning → cold-read
- 2026-12-01T22:44:04Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:44:04Z plan-loop cold-read → planning
- 2026-12-01T22:44:06Z plan-loop planning → cold-read
- 2026-12-01T22:44:43Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:44:43Z plan-loop cold-read → planning
- 2026-12-01T22:44:49Z plan-loop planning → to-approve
- 2026-12-01T22:46:41Z plan-loop: changed owner
- 2026-12-01T22:46:41Z plan-loop to-approve → backlog
- 2026-12-12T00:09:07Z witty-amber-marten: changed summary
- 2026-12-12T00:09:07Z witty-amber-marten backlog → dropped
