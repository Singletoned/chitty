from pathlib import Path
from tempfile import TemporaryDirectory

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.check import check_paths
from chitty.config import load_repo_config
from chitty.store import Repo
from tests import examples
from tests.support import CONFIG


@settings(max_examples=examples(80), deadline=None)
@given(
    suffix=st.one_of(
        st.integers(min_value=1, max_value=99999).map(str),
        st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", min_size=1, max_size=8).filter(
            lambda s: any(c.isalpha() for c in s)
        ),
    ),
    archived=st.booleans(),
    configured=st.booleans(),
    case=st.data(),
)
def test_id_matches_path(suffix, archived, configured, case):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "chitty.toml").write_text(CONFIG)
        directory = root / "chitty" / ("tasks" if configured else "other")
        if archived:
            directory /= "archive"
        directory.mkdir(parents=True)
        path = directory / f"TASK-{suffix}--example.md"
        path.write_text("broken contents are still selectable")
        repo = Repo(root, load_repo_config(root))
        spelling = "".join(
            case.draw(st.sampled_from([c.lower(), c.upper()])) if c.isalpha() else c
            for c in f"TASK-{suffix}"
        )
        assert check_paths(repo, [spelling]) == [path]
        if suffix.isdigit():
            assert check_paths(repo, [suffix]) == [path]
        assert check_paths(repo, ["relative.md", spelling, "a/b"]) == [
            Path("relative.md"),
            path,
            Path("a/b"),
        ]
