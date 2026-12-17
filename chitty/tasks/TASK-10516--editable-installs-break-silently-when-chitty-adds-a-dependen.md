---
title: Editable installs break silently when chitty adds a dependency
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-16
moved_from: TASK-QCG6M3
---

## Description

On 2026-12-12 every `chitty` command in echonomicon failed with `ModuleNotFoundError: No module named 'tomlkit'`. Echonomicon installs Chitty editable into its `.venv` (`uv pip install -e ../chitty`, as its CLAUDE.md says), and the Chitty source had since added `tomlkit` as a dependency. An editable install picks up new code but not new dependencies, so the CLI crashed on import with a bare traceback. The fix was `uv pip install -e ../chitty` again (0.1.27 metadata -> 0.14.0, plus `tomlkit`).

Cost: a failed command and diagnosis time. Every project with an editable install hits this after each dependency change.

Suggested change: wrap the CLI entry point's imports so an `ImportError` prints "Chitty's dependencies changed; reinstall with `uv pip install -e <chitty checkout>`" (Chitty knows its own source path from `chitty.__file__`), or keep Chitty's runtime dependencies to the standard library.

## Notes

### 2026-12-16T20:55:01Z golden-white-urchin

Suggestion origin: echonomicon

## History

- 2026-12-16T20:55:00Z golden-white-urchin → backlog
- 2026-12-16T20:55:01Z golden-white-urchin: changed notes
- 2026-12-16T20:59:18Z golden-white-urchin: changed priority
- 2026-12-16T20:59:18Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QCG6M3
- 2026-12-17T12:11:41Z plan-loop: changed owner
- 2026-12-17T12:11:41Z plan-loop to-plan → planning
