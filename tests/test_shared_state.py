import shutil

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.config import PROJECT_NAME_RE, chitty_data_path
from chitty.errors import ChittyError
from chitty.shared_state import project_prefixes, record_project
from tests.conftest import RepoDirs


@settings(deadline=None)
@given(
    st.lists(
        st.tuples(
            st.from_regex(PROJECT_NAME_RE, fullmatch=True), st.from_regex(r"[A-Z]+", fullmatch=True)
        ),
        max_size=20,
    )
)
def test_project_prefixes(repo: RepoDirs, calls):
    shutil.rmtree(chitty_data_path() / "shared", ignore_errors=True)
    latest = {}
    for slug, prefix in calls:
        record_project(slug, prefix)
        latest[slug] = prefix
    expected = {}
    for slug, prefix in latest.items():
        expected.setdefault(prefix, []).append(slug)
    for slugs in expected.values():
        slugs.sort()
    assert project_prefixes() == expected
    for slug, prefix in [("../bad", "GOOD"), ("valid", "bad"), ("", "GOOD"), ("valid", "")]:
        with pytest.raises(ChittyError):
            record_project(slug, prefix)
        assert project_prefixes() == expected
