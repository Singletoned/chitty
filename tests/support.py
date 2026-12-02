import os
import tempfile
import textwrap
import unittest
from collections.abc import Mapping
from pathlib import Path
from unittest import mock

from chitty.config import CHITTY_VERSION

CONFIG = textwrap.dedent(
    f"""
    format = 1
    default_context = "tasks"
    chitty_version = "{CHITTY_VERSION}"
    workflow = "runner"
    autocommit = false
    check = "true"
    agent_command = "pi --chitty-{{mode}} {{id}}"

    [contexts.tasks]
    prefix = "TASK"

    [contexts.human]
    prefix = "HUMAN"
    """
).lstrip()


def isolated_environ(environ: Mapping[str, str], tmp: Path) -> dict[str, str]:
    excluded = {
        "CHITTY_ROOT",
        "CHITTY_ACTOR",
        "CLAUDE_CODE_SESSION_ID",
        "PI_CODING_AGENT",
        "CHITTY_PI_SESSION_ID",
        "PI_SESSION_ID",
        "CODEX_THREAD_ID",
        "CODEX_SESSION_ID",
        "ANTIGRAVITY_CONVERSATION_ID",
    }
    result = {k: v for k, v in environ.items() if k not in excluded}
    result["HOME"] = str(tmp / "home")
    result["XDG_CONFIG_HOME"] = str(tmp / "config")
    result["XDG_DATA_HOME"] = str(tmp / "data")
    result["GIT_CONFIG_COUNT"] = "1"
    result["GIT_CONFIG_KEY_0"] = "init.defaultBranch"
    result["GIT_CONFIG_VALUE_0"] = "main"
    return result


class RepoTestCase(unittest.TestCase):
    """Each test gets a fresh repo and XDG config/data homes in a temp dir."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.tmp = Path(directory.name).resolve()
        self.root = self.tmp / "repo"
        self.root.mkdir()
        (self.root / "chitty.toml").write_text(CONFIG)
        self.config_home = self.tmp / "config"
        environ = isolated_environ(os.environ, self.tmp)
        patcher = mock.patch.dict(os.environ, environ, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
