from hypothesis import given
from hypothesis import strategies as st

from tests.support import duplicate_test_runs

KEY_POOL = 4

pairs = st.lists(
    st.tuples(st.text(min_size=1), st.integers(0, KEY_POOL - 1)),
    unique_by=lambda pair: pair[0],
)


@given(pairs)
def test_duplicate_test_runs(items):
    """`duplicate_test_runs` groups node IDs sharing a key in input order, so the collection guard
    catches copied tests and names each copy.
    """
    keys = [key for _, key in items]
    repeated = [key for index, key in enumerate(keys) if keys.index(key) == index]
    repeated = [key for key in repeated if keys.count(key) > 1]
    expected = [[node_id for node_id, key in items if key == wanted] for wanted in repeated]

    assert duplicate_test_runs(items) == expected
    if len(set(keys)) == len(keys):
        assert duplicate_test_runs(items) == []
