import contextlib
import io
import json
import os
import threading
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty import upgrade
from chitty.cli import main


class _PyPIHandler(BaseHTTPRequestHandler):
    requests = 0
    version = "0.1.31"

    def do_GET(self):
        type(self).requests += 1
        body = json.dumps({"info": {"version": self.version}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


@dataclass
class Data:
    pending: Path
    count: Path


@pytest.fixture
def data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    pending = tmp_path / "chitty" / "pending-release"
    pending.parent.mkdir(parents=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), _PyPIHandler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    _PyPIHandler.requests = 0
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(upgrade, "_is_editable_install", lambda: False)
    monkeypatch.setattr(
        upgrade, "PYPI_URL", f"http://{server.server_address[0]}:{server.server_address[1]}"
    )
    monkeypatch.setattr(upgrade, "UPGRADE_RETRY_SECONDS", 0)
    monkeypatch.setattr(upgrade, "__version__", "0.1.30")
    yield Data(pending, pending.parent / "upgrade-count")
    server.shutdown()
    server.server_close()
    thread.join()


def test_main_alerts_after_release_and_preserves_exit(data: Data):
    """After `make release`, commands alert once PyPI has the new version, keep their own
    exit code, and stop once the upgrade is installed.
    """
    data.pending.write_text("0.1.31\n")
    os.utime(data.pending, (0, 0))
    output = io.StringIO()
    with contextlib.redirect_stderr(output):
        _PyPIHandler.version = "0.1.30"
        upgrade.check_for_upgrade()
    assert output.getvalue() == ""
    assert _PyPIHandler.requests == 1

    _PyPIHandler.version = "0.1.31"
    with (
        mock.patch("chitty.cli.cli", side_effect=SystemExit(7)),
        pytest.raises(SystemExit) as raised,
        contextlib.redirect_stderr(output),
    ):
        main()
    assert raised.value.code == 7
    assert _PyPIHandler.requests == 2
    assert data.pending.read_text() == "0.1.31\nout\n"
    assert "chitty 0.1.31 is out" in output.getvalue()

    with mock.patch.object(upgrade, "__version__", "0.1.31"):
        upgrade.check_for_upgrade()
    assert not data.pending.exists()
    assert _PyPIHandler.requests == 2


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(elapsed=st.integers(min_value=0, max_value=120))
def test_retry_waits_after_last_check(data: Data, monkeypatch: pytest.MonkeyPatch, elapsed: int):
    """A pending release is checked only once its retry interval has elapsed."""
    last_check = 1_700_000_000
    data.pending.write_text("0.1.31\n")
    os.utime(data.pending, (last_check, last_check))
    _PyPIHandler.requests = 0
    monkeypatch.setattr(_PyPIHandler, "version", "0.1.30")
    monkeypatch.setattr(upgrade, "UPGRADE_RETRY_SECONDS", 60)
    monkeypatch.setattr(upgrade, "_now", lambda: last_check + elapsed)

    upgrade.check_for_upgrade()

    assert _PyPIHandler.requests == (1 if elapsed >= 60 else 0)


def test_failed_request_keeps_pending_release(data: Data):
    """A failed PyPI request keeps the pending release, so the alert is still checked later."""
    data.pending.write_text("0.1.31\n")
    with mock.patch.object(upgrade.urllib.request, "urlopen", side_effect=OSError):
        upgrade.check_for_upgrade()
        upgrade.check_for_upgrade()
    assert data.pending.read_text() == "0.1.31\n"


def test_unreadable_file_is_ignored(data: Data):
    """An unreadable pending-release file is ignored, so upgrade advice never breaks a command."""
    data.pending.write_text("0.1.31\n")
    original_read_text = Path.read_text

    def unreadable(path: Path) -> str:
        if path == data.pending:
            raise OSError("unreadable")
        return original_read_text(path)

    with mock.patch.object(Path, "read_text", unreadable):
        upgrade.check_for_upgrade()
    assert data.pending.exists()
    assert _PyPIHandler.requests == 0


def test_checks_pypi_on_100th_command(data: Data):
    """PyPI is checked only every 100th command, so commands stay fast and offline-friendly."""
    for _ in range(99):
        upgrade.check_for_upgrade()
    assert _PyPIHandler.requests == 0
    assert data.count.read_text() == "99"

    upgrade.check_for_upgrade()

    assert _PyPIHandler.requests == 1
    assert data.count.read_text() == "0"
    assert data.pending.read_text() == "0.1.31\nout\n"


def test_failed_pypi_check_leaves_reset_count(data: Data):
    """A failed PyPI check still resets the count, so a network outage is not retried every
    command.
    """
    data.count.write_text("99")
    with mock.patch.object(upgrade.urllib.request, "urlopen", side_effect=OSError):
        upgrade.check_for_upgrade()
    assert data.count.read_text() == "0"
    assert not data.pending.exists()


def test_editable_install_is_silent(data: Data):
    """An editable install never checks for upgrades, since developers run the source."""
    data.pending.write_text("0.1.31\n")
    with mock.patch.object(upgrade, "_is_editable_install", return_value=True):
        upgrade.check_for_upgrade()
    assert data.pending.exists()
    assert not data.count.exists()
