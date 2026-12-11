---
title: 'Managed block: setup is the main-checkout exception'
status: done
labels:
  - untestable
  - owner:human
priority: high
difficulty: low
created: 2026-12-11
moved_from: TASK-FYJYW7
---

## Description

The managed `AGENTS.md` block (`src/chitty/guide.md`) says: "Never commit your changes on `main`", and to use a `plan/` or `hotfix/` worktree outside ticket work. But `chitty init` refuses linked worktrees (`src/chitty/store.py`, "cannot run in linked worktree"), and `chitty guide setup` says setup changes belong in the main checkout. In plinth on 2026-12-09 an agent made a useless `plan/runner-setup` worktree and then had to break the rule to set up the runner.

Change: add one sentence to that paragraph of `src/chitty/guide.md`: repository setup changes (`chitty init` and the config edits `chitty guide setup` describes) are the exception, and are made and committed in the main checkout. Do not change the setup guide's own steps, such as trying commands in a throwaway worktree. Every agent reads the block, so cut words elsewhere in the same paragraph to keep its length about the same.

Out of scope: letting `chitty init` run in a worktree.

## Plan

Update the `main`-branch paragraph in `src/chitty/guide.md` to add one sentence stating that repository setup changes (`chitty init` and `chitty guide setup` config edits) are the exception and are made and committed in the main checkout, while tightening the rest of the paragraph so it stays roughly the same length (4 lines, ~44 words vs 41). Leave `AGENTS.md`, `chitty.toml`, and `src/chitty/roles/setup.md` untouched. Run `make check` and `make test`, commit, write the handoff summary, and move the ticket to `review`.

## Notes

### 2026-12-11T18:35:32Z quick-fawn-urchin

Reviewed: `src/chitty/guide.md` adds one sentence stating setup changes (`chitty init` and `chitty guide setup` config edits) are the main-checkout exception and trims the surrounding paragraph to keep length about the same (4 lines, 44 words vs 41); `AGENTS.md`, `chitty.toml`, and `src/chitty/roles/setup.md` are untouched. Verified with `.venv/bin/ruff format --check .`, `.venv/bin/ruff check --no-fix .`, `.venv/bin/pyright`, and `TEST_TIER=check .venv/bin/pytest -q tests/test_guide_workflow_block.py tests/test_guide_workflow.py tests/test_guide_setup.py tests/test_init_workflow.py tests/test_mcp.py` (89 passed, 75 subtests passed).

## Summary

Updated the `main`-branch paragraph in `src/chitty/guide.md` to add one sentence documenting the main-checkout exception for repository setup changes (`chitty init` and `chitty guide setup` config edits), made and committed in the main checkout, while tightening the rest of the paragraph to keep the length about the same (4 lines, 44 words vs 41 previously). Left `AGENTS.md`, `chitty.toml`, and `src/chitty/roles/setup.md` untouched. Verified with `make check` and `uv run pytest tests/test_guide_workflow_block.py tests/test_guide_workflow.py tests/test_guide_setup.py tests/test_init_workflow.py tests/test_mcp.py` (89 passed).

## History

- 2026-12-11T09:39:33Z youthful-russet-wren → backlog
- 2026-12-11T09:39:33Z youthful-russet-wren: changed notes
- 2026-12-11T09:42:38Z youthful-russet-wren backlog → planning
- 2026-12-11T09:42:51Z youthful-russet-wren: replaced notes; changed title, labels, priority, difficulty, description
- 2026-12-11T09:44:01Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:44:24Z youthful-russet-wren: cold read
- 2026-12-11T09:44:27Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:45:24Z youthful-russet-wren: changed description
- 2026-12-11T09:46:33Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:46:47Z youthful-russet-wren: cold read
- 2026-12-11T09:46:50Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:49:29Z youthful-russet-wren: changed owner
- 2026-12-11T09:49:29Z youthful-russet-wren planning → todo
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-FYJYW7
- 2026-12-11T10:26:48Z vivid-ebony-marten: changed owner
- 2026-12-11T10:26:48Z vivid-ebony-marten todo → doing
- 2026-12-11T10:28:58Z vivid-ebony-marten: ran work with agent_commands.agy
- 2026-12-11T10:31:47Z vivid-ebony-marten: wrote the plan
- 2026-12-11T10:34:48Z vivid-ebony-marten: changed owner, summary
- 2026-12-11T10:34:48Z vivid-ebony-marten doing → review
- 2026-12-11T18:35:32Z quick-fawn-urchin: changed notes
- 2026-12-11T18:35:32Z quick-fawn-urchin review → done
