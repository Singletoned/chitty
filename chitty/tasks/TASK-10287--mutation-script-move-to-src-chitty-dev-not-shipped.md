---
title: 'Mutation script: move to `src/chitty_dev/`, not shipped'
status: done
labels:
  - epic:TASK-10152
created: 2026-12-03
moved_from: TASK-YF7XWY
---

## Description

`tests/test_mutate.py` loads `scripts/mutate.py` by file path with `importlib`, and pyright does not check the script. Decided here: Python logic that tests call lives in a new package, `src/chitty_dev/`, for tools used only to develop Chitty. The wheel ships only `chitty`, so `chitty_dev` is not published in it; the editable install makes it importable. This ticket adds the package with `mutate.py` as its first module.

- Add `src/chitty_dev/__init__.py` with a one-line docstring saying so.
- `git mv scripts/mutate.py src/chitty_dev/mutate.py`. Behaviour stays the same. Pyright is strict in `src`: annotate the lists `sections` and `survivors`.
- `Makefile`, target `mutate`: run `uv run python -m chitty_dev.mutate`.
- `tests/test_mutate.py`: import with `from chitty_dev import mutate`, run the module with `-m chitty_dev.mutate`, and correct the docstring that names the script.
- `pyproject.toml`: add `"src/chitty_dev/"` to `also_copy` in `[tool.mutmut]`. Mutmut removes the checkout's `src` from `sys.path`, so without the copy the tests cannot import `chitty_dev`.
- `scripts/README.md`: at the top, say that new Python logic with tests goes in `src/chitty_dev/`, scripts that mainly run other programs stay in `scripts/`, and older scripts move over one by one.

Leave `chitty_dev` out of `source_paths`: mutation testing stays on the shipped package.

These stay in `scripts/`, because each mainly runs other programs (`git`, `gh`, `uv`, `make`) and its tests run it as a process: `release.sh`, `tree_hash.sh` and `watch_release.py`.

Out of scope: `release_version.py`, `test_timings.py` and `retro.py` (own tickets), `plan_loop.py`, and changing the tests' checks.

No new property test: the code only moves, and existing tests cover it.

## Acceptance Criteria

- [ ] `git ls-files scripts/mutate.py` and `git grep -nE 'importlib|scripts/mutate' -- tests/test_mutate.py Makefile` print nothing.
- [ ] `.venv/bin/python -c 'import chitty_dev.mutate'` succeeds, and `rm -rf tmp/wheel && uv build --wheel -o tmp/wheel && unzip -l tmp/wheel/*.whl` lists no `chitty_dev` file.
- [ ] Regression tests: `tests/test_mutate.py` passes, and `make check` passes.

## Plan

Move the mutation tool into an editable-only development package, update its callers and mutmut copy configuration, then run its regression tests, type checks and wheel inspection.

## Notes

### 2026-12-04T09:31:29Z quick-maroon-zander

Reviewed: The move preserves behaviour and meets the stated requirements.
1: pass - git ls-files and git grep commands returned no matches.
2: pass - .venv/bin/python imported chitty_dev.mutate; uv build --wheel and unzip -l showed no chitty_dev files.
3: pass - .venv/bin/python -m pytest tests/test_mutate.py -q: 3 passed; make check passed.

## Summary

Moved the mutation tool into the editable-only development package, updated its callers and mutmut configuration, and verified regression tests, checks and wheel contents.

## History

- 2026-12-03T15:29:01Z plan-loop → to-plan
- 2026-12-03T15:31:32Z plan-loop: renumbered from TASK-YF7XWY
- 2026-12-03T23:18:52Z plan-loop: changed owner
- 2026-12-03T23:18:52Z plan-loop to-plan → planning
- 2026-12-03T23:21:20Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T23:21:20Z plan-loop planning → cold-read
- 2026-12-03T23:22:56Z plan-loop: changed description, acceptance criteria
- 2026-12-03T23:23:04Z plan-loop cold-read → planning
- 2026-12-03T23:23:11Z plan-loop planning → to-approve
- 2026-12-04T09:03:14Z human: changed owner
- 2026-12-04T09:03:14Z human to-approve → todo
- 2026-12-04T09:24:00Z nimble-dusky-vole todo → doing
- 2026-12-04T09:25:49Z nimble-dusky-vole: wrote the plan
- 2026-12-04T09:26:32Z nimble-dusky-vole: changed summary
- 2026-12-04T09:28:14Z nimble-dusky-vole doing → review
- 2026-12-04T09:31:29Z quick-maroon-zander: changed notes
- 2026-12-04T09:31:29Z quick-maroon-zander review → done
