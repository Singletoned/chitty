import os
import unittest
from pathlib import Path

from chitty.config import search_root


def test_tests_start_outside_any_chitty_repo() -> None:
    assert search_root(Path.cwd()) is None
    assert "CHITTY_ROOT" not in os.environ


class TestIsolation(unittest.TestCase):  # noqa: TID251 - verifies plain unittest isolation
    def test_unittest_tests_start_outside_any_chitty_repo(self) -> None:
        assert search_root(Path.cwd()) is None
        assert "CHITTY_ROOT" not in os.environ
