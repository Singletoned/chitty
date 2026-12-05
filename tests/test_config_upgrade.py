import tomllib

from hypothesis import example, given

from chitty.config import CHITTY_VERSION, load_repo_config
from chitty.store import upgrade_config
from tests.config_strategies import valid_configs
from tests.conftest import RepoDirs


@given(valid_configs())
def test_upgrade_moves_prefix_to_top_level(repo: RepoDirs, case):
    """`upgrade_config` adds the default context's prefix at top level, keeps the context tables,
    and is idempotent, so upgrades never change ticket IDs.
    """
    text, pyproject = case
    path = repo.root / ("pyproject.toml" if pyproject else "chitty.toml")
    (repo.root / ("chitty.toml" if pyproject else "pyproject.toml")).unlink(missing_ok=True)
    path.write_text(text)
    config = load_repo_config(repo.root)
    selected = config.contexts[config.default_context]
    updated = upgrade_config(text, pyproject, "example", config, workflow=config.workflow)
    path.write_text(updated)
    result = load_repo_config(repo.root)
    data = tomllib.loads(text)
    new_data = tomllib.loads(updated)
    old = data["tool"]["chitty"] if pyproject else data
    new = new_data["tool"]["chitty"] if pyproject else new_data
    assert new["prefix"] == selected.prefix
    assert result.contexts[result.default_context].old_prefixes == selected.old_prefixes
    assert new.get("contexts") == old.get("contexts")
    assert (
        upgrade_config(updated, pyproject, "example", result, workflow=result.workflow) == updated
    )


@example(
    (
        (
            '[tool.chitty] # settings\nformat = 1\ndefault_context = "tasks"\n'
            'autocommit = false\n[tool.chitty.contexts.tasks]\nprefix = "TASK"\n'
        ),
        True,
    )
)
@example(
    (
        (
            'format = 1\ndefault_context = "tasks"\nautocommit = false\n'
            'chitty_version = "0.4.2" # old\n[contexts.tasks]\nprefix = "TASK"\n'
        ),
        False,
    )
)
@example(
    (
        (
            'format = 1\ndefault_context = "tasks"\nautocommit = false\n'
            'contexts = { tasks = { prefix = "TASK" } }'
        ),
        False,
    )
)
@given(valid_configs())
def test_upgrade_keeps_old_config(repo: RepoDirs, case):
    """`upgrade_config` keeps every existing setting and stamps the current `chitty_version`, so
    upgrading never loses a user's config.
    """
    text, pyproject = case
    for name in ("chitty.toml", "pyproject.toml"):
        (repo.root / name).unlink(missing_ok=True)
    path = repo.root / ("pyproject.toml" if pyproject else "chitty.toml")
    path.write_text(text)
    config = load_repo_config(repo.root)
    updated = upgrade_config(text, pyproject, "example", config, workflow=config.workflow)
    path.write_text(updated)
    new_config = load_repo_config(repo.root)
    old_data = tomllib.loads(text)
    new_data = tomllib.loads(updated)
    old_settings = old_data["tool"]["chitty"] if pyproject else old_data
    new_settings = new_data["tool"]["chitty"] if pyproject else new_data
    old_settings.pop("chitty_version", None)
    assert new_settings["chitty_version"] == CHITTY_VERSION

    def contains(old, new):
        for key, value in old.items():
            assert key in new
            if isinstance(value, dict):
                contains(value, new[key])
            else:
                assert value == new[key]

    contains(old_data, new_data)
    assert (
        upgrade_config(updated, pyproject, "example", new_config, workflow=new_config.workflow)
        == updated
    )
