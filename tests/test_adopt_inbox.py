from chitty.config import inbox_path
from chitty.inbox import suggest, suggestion_id
from chitty.store import Repo, load_repo_config
from tests.conftest import RepoDirs


def test_adopt_ownerless(repo: RepoDirs, monkeypatch):
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    path = suggest("ownerless", "Adopt me", None, True, repo.root)
    store = Repo(repo.root, load_repo_config(repo.root))
    from chitty.inbox import pull

    result = pull(store, [suggestion_id(path)], project="ownerless")
    assert len(result.task_ids) == 1
    assert not inbox_path("ownerless").exists()
