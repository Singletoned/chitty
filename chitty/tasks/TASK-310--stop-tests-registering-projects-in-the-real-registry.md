---
title: Stop tests registering projects in the real registry
status: planning
labels:
  - epic:TASK-635
difficulty: low
owner: plan-loop
created: 2026-11-12
---

## Description

Tests may register projects in the real inbox registry, `~/.local/share/chitty/inbox/`. On this machine, `tmp-du8c1ni` (2026-11-24) points at a Python temporary directory, and `tmps0tf3zag` (2026-11-18) at a Python temporary directory inside a ticket worktree. A full test run on 2026-11-06 left the registry unchanged (`TASK-169`), so these came from a test added since or from an agent's script; nobody knows which. `RepoTestCase` in `tests/support.py` points `XDG_DATA_HOME` at a temporary directory, but many tests are plain `unittest.TestCase` classes. If one of them runs `init_repo` or `chitty init` on a new repository, `register_project` in `src/chitty/config.py` writes to the real data home. So do `chitty suggest` with a path and `chitty inbox --pull`.

Fix the cause once for every test, not class by class. Add `tests/conftest.py`, which sets `XDG_DATA_HOME` to a fresh temporary directory for the whole pytest session, before any test runs. Each `pytest-xdist` worker gets its own. Set it in `os.environ` so `chitty` subprocesses started by tests inherit it. Tests that set their own `XDG_DATA_HOME` (`RepoTestCase`, `tests/test_retro.py`, `tests/test_upgrade.py` and others) keep doing so.

Out of scope:

- Agents probing by hand in scratchpads, and worker trials (`scripts/worker_trial/run_trial.sh` gives each trial its own project name on purpose). Their registrations die with their directories, and `TASK-50` hides dead ones.
- Deleting the leftover registrations already on this machine.
- `XDG_CONFIG_HOME` and `HOME`: reading the real global config does not write to the registry.

No property test suits this: it is a fixed environment setting with no inputs to vary.

## Acceptance Criteria

- [ ] New test `tests/test_data_home_isolation.py::DataHomeIsolationTest::test_data_home_is_temporary`, a plain `unittest.TestCase`, asserts that `chitty_data_path()` from `src/chitty/config.py`, resolved, is inside `Path(tempfile.gettempdir()).resolve()`. It fails without `tests/conftest.py` when `XDG_DATA_HOME` is unset.

## Notes

### 2026-12-05T10:01:26Z mellow-ginger-raven

Released 2026-12-05 with the person's agreement: the plan-loop session was interrupted during its cold read and left no record, so the ticket sat claimed. The partial plan above is kept; re-check it and cold-read before `todo`.

## History

- 2026-11-12T21:43:35Z kind-yellow-vole → backlog
- 2026-11-12T21:43:37Z kind-yellow-vole: changed notes
- 2026-11-17T17:55:08Z kind-umber-toad: changed notes
- 2026-11-24T22:40:04Z zesty-coral-newt: changed notes
- 2026-11-30T19:13:58Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T20:31:13Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:49Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:02:34Z plan-loop: changed owner
- 2026-12-01T23:02:34Z plan-loop to-plan → planning
- 2026-12-01T23:03:44Z plan-loop: replaced notes; changed difficulty, description, acceptance criteria
- 2026-12-01T23:03:44Z plan-loop planning → cold-read
- 2026-12-01T23:03:50Z plan-loop: changed acceptance criteria
- 2026-12-01T23:04:09Z plan-loop: changed description
- 2026-12-05T10:01:26Z mellow-ginger-raven: changed owner, notes
- 2026-12-05T10:01:26Z mellow-ginger-raven cold-read → to-plan
- 2026-12-05T23:34:34Z plan-loop: changed owner
- 2026-12-05T23:34:34Z plan-loop to-plan → planning
