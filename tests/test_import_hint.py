import json
import os
import shlex
import subprocess
import sys
from importlib import metadata
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.import_hint import import_hint


@given(
    name=st.sampled_from(["click", "other.module", "chitty_extra"]),
    path=st.text(alphabet="abc XYZ'\";$()", min_size=1),
    error_type=st.sampled_from([ImportError, ModuleNotFoundError]),
)
def test_editable_hint_quotes_source(name, path, error_type):
    source = Path("/tmp") / path
    direct_url = json.dumps({"url": source.as_uri(), "dir_info": {"editable": True}})
    hint = import_hint(error_type("failed", name=name), direct_url)
    assert hint is not None
    assert name in hint
    assert shlex.split(hint.split("Reinstall: ", 1)[1]) == [
        "uv",
        "pip",
        "install",
        "-e",
        str(source),
    ]


@pytest.mark.parametrize("name", ["chitty", "chitty.cli", "chitty.internal.module"])
@pytest.mark.parametrize(
    "direct_url",
    [
        None,
        "{}",
        '{"dir_info": {"editable": false}}',
        '{"url": "file:///tmp/a", "dir_info": {"editable": true}}',
    ],
)
def test_no_hint_for_internal_or_noneditable(name, direct_url):
    assert import_hint(ImportError("failed", name=name), direct_url) is None
    assert import_hint(ImportError("failed", name="click"), None) is None
    assert import_hint(ImportError("failed", name="click"), "{}") is None


@pytest.mark.parametrize("blocked", ["click", "chitty.model"])
def test_console_entrypoint_import_failure(tmp_path, blocked):
    entry = next(
        ep
        for ep in metadata.distribution("chitty").entry_points
        if ep.group == "console_scripts" and ep.name == "chitty"
    )
    (tmp_path / "sitecustomize.py").write_text(
        "import sys\n"
        "class Block:\n"
        "    def find_spec(self, fullname, path=None, target=None):\n"
        f"        if fullname == {blocked!r}:\n"
        "            raise ModuleNotFoundError('blocked for test', name=fullname)\n"
        "sys.meta_path.insert(0, Block())\n"
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(tmp_path)
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                f"from importlib.metadata import EntryPoint; "
                f"EntryPoint(name='chitty', value={entry.value!r}, "
                "group='console_scripts').load()()"
            ),
        ],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert result.returncode != 0
    assert "Traceback (most recent call last)" in result.stderr
    assert "blocked for test" in result.stderr
    assert ("Reinstall: " in result.stderr) == (blocked == "click")
