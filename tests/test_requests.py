from concurrent.futures import ProcessPoolExecutor

from chitty.shared_state import send_request


def _send(_: int) -> str:
    return send_request("plinth", "app", "Title", "Description")


def test_concurrent_sends_get_distinct_ids(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    with ProcessPoolExecutor(max_workers=20) as pool:
        ids = list(pool.map(_send, range(20)))
    assert set(ids) == {f"REQ-{number}" for number in range((1), 21)}
