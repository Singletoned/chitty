---
title: Hide dead empty inbox registrations from project lists
status: done
labels:
  - epic:TASK-635
difficulty: low
created: 2026-10-28
---

## Description

Each project inbox is a directory `~/.local/share/chitty/inbox/<project>/` whose `repo` file records the repository that owns the name. Tests, worker trials and agent probes leave registrations behind whose `repo` names a directory that has since been deleted. On 2026-12-01 this machine had 35 such inboxes, all holding nothing but `repo`. Their names fill the `known projects:` list in the `unknown project` error, shell completion for `chitty suggest` and `chitty inbox`, and the foreign project names used to skip cited ticket IDs (`src/chitty/store.py`, the `registered_projects()` call in `Repo`).

Change `registered_projects()` in `src/chitty/config.py` to leave out dead registrations. It stays read-only: it deletes nothing and prints nothing, so it is safe in completion and lookups and cannot race with `register_project`. A registration is dead when both hold:

- it has a `repo` file which, stripped, is non-empty and names a path that is not an existing directory (a missing path or a regular file);
- the inbox directory holds no entry (file or subdirectory) other than `repo`.

Inboxes with no `repo` file, an empty one (made by `chitty suggest --create`), a live path, or any other file (waiting suggestions, observations, `.processing` or `.done` files) are listed as today. Every caller sees the shorter list; dropping dead names from the foreign set is intended.

Hiding changes listing only, not delivery. `suggest` and `resolve_project` in `src/chitty/inbox.py` must still accept a hidden name, as they do today. Keep the `_is_project_path` test first so paths still load their `chitty.toml`; then treat a name as known when `inbox_path(name).is_dir()`, not when it is in the list. `register_project` already replaces a stale `repo` path with a warning when a live repository claims the name.

Out of scope: deleting dead inbox directories from disk (they are tiny and harmless once hidden); stopping tests and probes from registering projects (TASK-310); warning in `chitty suggest` when the target's repository is gone.

## Acceptance Criteria

- [x] A Hypothesis property test `tests/test_property_inbox.py::TestInboxProperties::test_registered_projects_hides_only_dead_inboxes` creates a fresh temporary `XDG_DATA_HOME` inside each example (a `TemporaryDirectory` plus `mock.patch.dict(os.environ, ...)`) and builds several inboxes there, varying the `repo` file (missing, empty, whitespace only, an existing directory, a missing path, a regular file) and other entries (none, a `suggestion-*.md`, an `observation-*.md`, a `.processing` file). `registered_projects()` returns exactly the sorted names that the rule in the Description, restated in the test, marks as not dead, and the sorted paths and bytes of every file under the inbox root are the same before and after. Fails today because dead inboxes are listed.
- [x] Regression tests: a new `tests/test_inbox.py::TestInbox::test_suggest_still_delivers_to_hidden_dead_registration` writes a dead, empty inbox `gone` and runs `suggest("gone", "Title", None, False, self.root)`; it succeeds and the suggestion file is in `inbox_path("gone")`. `tests/test_inbox.py::TestInbox::test_pull_replaces_stale_registration` and `make check` pass.

## Plan

Add an isolated property test for listing and filesystem immutability, plus delivery and resolution regressions. Confirm the property fails before implementing a read-only dead-registration filter and directory-based name lookup; run formatting and checks.

## Notes

### 2026-12-01T22:59:36Z kind-teal-toad

Before the fix, the new property failed for one gone owner with no other entries: registered_projects returned project-00 instead of an empty list.

### 2026-12-01T23:09:54Z eager-yellow-zander

Reviewed: Listing and direct delivery meet the requirements.
1: pass - The property passed in make check; applying its test diff to the merge base and running pytest on test_registered_projects_hides_only_dead_inboxes failed with ['project-00'] != [] for a gone owner with no other entries.
2: pass - make check passed (1533 tests), including test_suggest_still_delivers_to_hidden_dead_registration and test_pull_replaces_stale_registration.

## Summary

Dead empty registrations are omitted from project listings without modifying inbox files; direct name delivery and resolution still work. Added isolated property and regression coverage. The property failed before the fix; make check passes.

## History

- 2026-10-28 → backlog
- 2026-11-30T20:31:12Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:09Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:54:19Z plan-loop: changed owner
- 2026-12-01T16:54:19Z plan-loop to-plan → planning
- 2026-12-01T16:55:38Z plan-loop: replaced notes; changed title, difficulty, description, acceptance criteria
- 2026-12-01T16:55:38Z plan-loop planning → cold-read
- 2026-12-01T16:56:28Z plan-loop: changed title, description, acceptance criteria
- 2026-12-01T16:56:44Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:57:35Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:57:35Z plan-loop cold-read → to-approve
- 2026-12-01T20:04:29Z human: changed owner
- 2026-12-01T20:04:29Z human to-approve → todo
- 2026-12-01T22:56:42Z kind-teal-toad todo → doing
- 2026-12-01T22:59:11Z kind-teal-toad: wrote the plan
- 2026-12-01T22:59:36Z kind-teal-toad: changed notes
- 2026-12-01T23:02:18Z kind-teal-toad: changed summary
- 2026-12-01T23:04:26Z kind-teal-toad doing → review
- 2026-12-01T23:09:54Z eager-yellow-zander: changed notes; ticked acceptance criteria
- 2026-12-01T23:09:54Z eager-yellow-zander review → done
