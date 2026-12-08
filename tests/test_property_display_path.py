from pathlib import Path

from hypothesis import example, given
from hypothesis import strategies as st

from chitty.run import display_path

segment = st.text(
    alphabet=st.characters(whitelist_categories=("L",), whitelist_characters=" "), min_size=1
)
segments = st.lists(segment, max_size=3)


@example(root_parts=["z"], parts=[])
@given(st.lists(segment, min_size=1, max_size=3), segments)
def test_paths(root_parts, parts):
    """`display_path` shows paths under the main checkout relative to it and others in full, without
    being fooled by shared name prefixes or `..`.
    """
    root = Path("/").joinpath(*root_parts)
    inside = root.joinpath(*parts)
    result = display_path(inside, root)
    assert root / result == inside
    assert result == str(inside.relative_to(root))
    outside = [
        root.with_name(root.name + "-x").joinpath(*parts),
        Path("/" + root_parts[0] + "-x").joinpath(*parts),
        root.parent / "z" / ".." / root.name / "seg",
    ]
    for path in outside:
        assert display_path(path, root) == str(path)
