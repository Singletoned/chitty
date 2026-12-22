from chitty.config import CHITTY_VERSION
from tests.conftest import CliRepo


def test_add_with_minimal_config(cli: CliRepo):
    """`chitty add` works with a minimal config naming only a prefix, using it in the file name."""
    import subprocess

    subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=cli.root, check=True)
    (cli.root / "chitty.toml").write_text(
        f'format = 1\nchitty_version = "{CHITTY_VERSION}"\nprefix = "WORK"\nautocommit = false\n'
    )
    cli.run("add", "-s", "todo", "x", "-d", "y")
    assert (cli.root / "chitty/tasks/WORK-1--x.md").is_file()
