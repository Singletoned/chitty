---
title: Linux worker trial tests lack Git identity in cloned repositories
status: dropped
created: 2026-12-04
---

## Description

`sh scripts/check_linux.sh` at commit `5ce545cc5` fails in `tests/test_worker_trial_hidden_tests.py::test_no_landed_tests_is_an_error` and `test_landed_test_path_with_space`: the fixture configures Git identity in the reference repository, clones it, then commits in the clone without configuring an identity. The Linux container has no global identity, so git commit exits 128. These tests do not use the repo or cli fixture and are outside TASK-10070.

## Notes

### 2026-12-04T20:05:32Z sunny-fawn-kestrel

Suggestion origin: chitty

## Summary

Obsolete: the worker trial tests and tooling were removed in eb9ec1759.

## History

- 2026-12-04T20:05:31Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:32Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:56Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:03:56Z sunny-fawn-kestrel backlog → dropped
