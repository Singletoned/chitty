import re
import tomllib
from collections import Counter

from hypothesis import given
from hypothesis import strategies as st

from chitty.config import CONFIG_LAYOUT, load_repo_config
from chitty.store import init_repo, standard_layout
from tests.config_strategies import valid_configs
from tests.conftest import RepoDirs


@given(valid_configs(), st.sampled_from(["work_model", "archive", "setup"]), st.booleans())
def test_layout_keeps_config(repo: RepoDirs, case, commented_key, crlf):
    """`standard_layout` reorders top-level settings without changing values, comments or other
    tables, so tidying a config never alters what it means.
    """
    text, pyproject = case
    start = text.index("\n", text.index("[tool.chitty]")) + 1 if pyproject else 0
    text = (
        text[:start]
        + f'# note\n# {commented_key} = "example"\n\n'
        + 'unknown = [\n  "value",\n]\n'
        + text[start:]
    )
    if crlf:
        text = text.replace("\n", "\r\n")
        start = text.index("\n", text.index("[tool.chitty]")) + 1 if pyproject else 0
    table = re.search(r"(?m)^\[", text[start:])
    boundary = start + table.start() if table else len(text)
    before, after = text[:start], text[boundary:]
    result = standard_layout(text, pyproject)
    assert result.startswith(before)
    assert result.endswith(after)
    assert tomllib.loads(result) == tomllib.loads(text)

    def comments(s):
        return Counter(line for line in s.splitlines() if line.lstrip().startswith("#"))

    assert comments(result) == comments(text)
    order = {key: i for i, key in enumerate(k for group in CONFIG_LAYOUT for k in group)}
    section = result[start : len(result) - len(after) if after else len(result)]
    keys = []
    for line in section.splitlines():
        match = re.match(r"^\s*(?:#\s*)?([\w-]+)\s*=", line)
        if match and match.group(1) in order:
            keys.append(order[match.group(1)])
    assert keys == sorted(keys)
    assert standard_layout(result, pyproject) == result
    for name in ("chitty.toml", "pyproject.toml"):
        (repo.root / name).unlink(missing_ok=True)
    (repo.root / ("pyproject.toml" if pyproject else "chitty.toml")).write_text(result)
    load_repo_config(repo.root)


def test_comments_and_unknown_keys_keep_their_order():
    """Commented-out known settings move to their slot while other comments and unknown keys keep
    their order, so user notes stay beside what they describe.
    """
    text = (
        '# ordinary\n"format" = 1\nz.part = 2\n'
        '# archive = "move"\n# format = 1\n# trailing\n[table]\nx = 1\n'
    )
    expected = (
        '# format = 1\n\n# archive = "move"\n\n'
        '# ordinary\n"format" = 1\nz.part = 2\n# trailing\n\n[table]\nx = 1\n'
    )
    assert standard_layout(text, False) == expected
    assert standard_layout(expected, False) == expected


def test_init_restores_shuffled_fresh_config(repo: RepoDirs):
    """`chitty init` puts a shuffled fresh config back in standard order, so every repo's config
    reads the same way.
    """
    path = repo.root / "chitty.toml"
    path.unlink()
    init_repo(repo.root, False, None, workflow="runner")
    fresh = path.read_text()
    assert standard_layout(fresh, False) == fresh
    section, tables = fresh.split("[", 1)
    blocks: list[str] = []
    pending: list[str] = []
    for line in section.splitlines():
        if not line:
            continue
        if line.startswith("#") and not re.match(r"^#\s*[A-Za-z0-9_-]+\s*=", line):
            pending.append(line)
        else:
            blocks.append("\n".join([*pending, line]))
            pending = []
    path.write_text("\n".join(reversed(blocks)) + "\n\n[" + tables)
    init_repo(repo.root, False, None, workflow="runner")
    assert path.read_text() == fresh
