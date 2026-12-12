import tomllib

from hypothesis import example, given

from chitty.config import CHITTY_VERSION, ignored_context_keys, load_repo_config
from chitty.store import upgrade_config
from tests.config_strategies import valid_configs
from tests.conftest import RepoDirs


@given(valid_configs())
def test_upgrade_moves_prefix_to_top_level(repo: RepoDirs, case):
    """Upgrading preserves effective prefixes, removes ignored keys and is idempotent."""
    text, pyproject = case
    path = repo.root / ("pyproject.toml" if pyproject else "chitty.toml")
    (repo.root / ("chitty.toml" if pyproject else "pyproject.toml")).unlink(missing_ok=True)
    path.write_text(text)
    config = load_repo_config(repo.root)
    selected = config.contexts[config.default_context]
    updated = upgrade_config(text, pyproject, "example", config, workflow=config.workflow)
    path.write_text(updated)
    result = load_repo_config(repo.root)
    new_data = tomllib.loads(updated)
    new = new_data["tool"]["chitty"] if pyproject else new_data
    assert new["prefix"] == selected.prefix
    assert result.contexts[result.default_context].old_prefixes == selected.old_prefixes
    assert not ignored_context_keys(new)
    assert result.contexts[result.default_context].prefix == selected.prefix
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
    """Upgrading keeps non-context settings and stamps the current version."""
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
    old_settings.pop("contexts", None)
    assert not ignored_context_keys(new_settings)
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


def test_init_deletes_ignored_context_keys(cli):
    path = cli.root / "chitty.toml"
    path.write_text(
        'format = 1\nautocommit = false\nprefix = "TASK"\n'
        '[contexts.tasks]\nprefix = "TASK"\n'
        '[contexts.human] # human table\n# human note\nprefix = "HUMAN" # human prefix\n'
        "review = false\n"
        '[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
        '[agent_commands]\n# keep this comment\ncustom = "agent {prompt}"\n'
    )
    output = cli.run("init").stdout
    text = path.read_text()
    assert "[contexts." not in text
    assert all(comment in text for comment in ("# human table", "# human note", "# human prefix"))
    assert '[agent_commands]\n# keep this comment\ncustom = "agent {prompt}"' in text
    for name in (
        "tasks.prefix",
        "human.prefix",
        "human.review",
        "backlog.prefix",
        "backlog.random_ids",
    ):
        assert f"removed contexts.{name} (ignored since contexts were removed)" in output
    assert "ignored" not in cli.run("check").output
    cli.run("init")
    assert path.read_text() == text


def test_init_removes_empty_context_and_keeps_following_table_comment(cli):
    path = cli.root / "chitty.toml"
    path.write_text(
        'format = 1\nautocommit = false\nprefix = "TASK"\n'
        '[contexts.empty]\n[contexts.tasks]\nprefix = "TASK"\n'
        '# agent settings\n[agent_commands]\ncustom = "agent {prompt}"\n'
    )
    cli.run("init")
    text = path.read_text()
    assert "[contexts." not in text


def test_init_keeps_comment_before_following_table(cli):
    path = cli.root / "chitty.toml"
    path.write_text(
        'format = 1\nautocommit = false\nprefix = "TASK"\n'
        '[contexts.tasks]\nprefix = "TASK"\n'
        '# agent settings\n[agent_commands]\ncustom = "agent {prompt}"\n'
    )
    cli.run("init")
    assert '# agent settings\n[agent_commands]\ncustom = "agent {prompt}"' in path.read_text()


def test_upgrade_removes_interleaved_pyproject_contexts(repo: RepoDirs):
    text = (
        '[tool.chitty]\nformat = 1\nprefix = "TASK"\nautocommit = false\n'
        '[tool.chitty.contexts.tasks]\nprefix = "TASK"\n'
        "[tool.other]\na = 1\n"
        '[tool.chitty.contexts.human]\nprefix = "HUMAN"\n'
    )
    (repo.root / "chitty.toml").unlink(missing_ok=True)
    (repo.root / "pyproject.toml").write_text(text)
    config = load_repo_config(repo.root)
    updated = upgrade_config(text, True, "example", config, workflow=config.workflow)
    data = tomllib.loads(updated)
    assert not data["tool"]["chitty"].get("contexts")
    assert "[tool.other]\na = 1\n" in updated


def test_init_keeps_default_context_prefix(cli):
    path = cli.root / "chitty.toml"
    path.write_text(
        'format = 1\nautocommit = false\ndefault_context = "tasks"\n'
        '[contexts.tasks]\nprefix = "NEW"\nold_prefixes = ["OLD"]\n'
    )
    cli.run("init")
    data = tomllib.loads(path.read_text())
    assert data["prefix"] == "NEW"
    assert data["old_prefixes"] == ["OLD"]
    assert not data.get("contexts")
    for prefix in ("NEW", "OLD"):
        folder = cli.root / "chitty" / "tasks"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{prefix}-1--example.md").write_text(
            "---\ntitle: Example\nstatus: backlog\ncreated: 2026-01-01\n---\n"
            "\n## Description\n\nExample\n"
        )
        assert prefix + "-1" in cli.run("show", prefix + "-1").stdout
