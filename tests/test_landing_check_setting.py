import re
import sys

import pytest

from chitty.config import landing_command
from chitty.errors import ChittyError
from chitty.run import _land_pending
from chitty.store import Repo
from tests.conftest import CliRepo, LandingRepo, ReviewMergeRepo


def test_prefers_landing_check_when_set():
    """`landing_check` overrides `check` when landing, so a slower full check can
    guard main while workers use a quick one.
    """
    assert landing_command("a", "b") == "b"


def test_landing_check_can_be_used_without_check():
    """`landing_check` alone is enough to land."""
    assert landing_command(None, "b") == "b"


def test_falls_back_to_check():
    """Without `landing_check`, landing runs `check`, so existing configs keep working."""
    assert landing_command("a", None) == "a"


def test_missing_both_names_check():
    """With neither setting, landing fails with an error naming `check`, so work is
    never landed unchecked.
    """
    with pytest.raises(ChittyError, match="check"):
        landing_command(None, None)


def test_empty_landing_check_is_not_treated_as_unset():
    """An empty `landing_check` is used as given rather than falling back to `check`."""
    assert landing_command("a", "") == ""


def test_blank_landing_check_is_rejected(cli: CliRepo):
    """A whitespace-only `landing_check` is refused when the config loads, since it
    would run no check at all.
    """
    config = cli.root / "chitty.toml"
    config.write_text('landing_check = "  "\n' + config.read_text())

    result = cli.run("list", exit_code=1)

    assert "landing_check: must not be empty" in result.stderr


def test_landing_check_is_a_known_setting(cli: CliRepo):
    """`landing_check` loads without an unknown-key warning."""
    config = cli.root / "chitty.toml"
    config.write_text('landing_check = "true"\n' + config.read_text())

    result = cli.run("list")

    assert "unknown configuration key" not in result.stderr


def test_review_uses_landing_check_when_set(review_repo: ReviewMergeRepo):
    """A passing review lands with `landing_check`, after the usual `check` runs."""
    configure_checks(review_repo, landing=True)
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure landing checks")
    review_repo.branch_for_review()

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → done"
    assert (review_repo.logs / "calls").read_text() == "check\ncheck\nlanding\n"


def test_review_falls_back_to_check_when_unset(review_repo: ReviewMergeRepo):
    """Without `landing_check`, a passing review lands with `check`."""
    configure_checks(review_repo, landing=False)
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure checks")
    review_repo.branch_for_review()

    review_repo.run("run", "--mode", "review")

    assert (review_repo.logs / "calls").read_text() == "check\ncheck\ncheck\n"


def configure_checks(review_repo: ReviewMergeRepo, landing: bool):
    script = review_repo.tmp / "record.py"
    script.write_text(
        "import sys\nfrom pathlib import Path\n"
        "with Path(sys.argv[1]).open('a') as log: log.write(sys.argv[2] + '\\n')\n"
    )
    config = review_repo.root / "chitty.toml"
    replacement = f'check = "{sys.executable} {script} {review_repo.logs / "calls"} check"'
    if landing:
        replacement += (
            f'\nlanding_check = "{sys.executable} {script} {review_repo.logs / "calls"} landing"'
        )
    config.write_text(re.sub(r"^check = .*$", replacement, config.read_text(), flags=re.MULTILINE))


def test_pending_uses_landing_check(landing: LandingRepo):
    """The runner lands pending tickets with `landing_check`, not `check`."""
    script = landing.tmp / "record.py"
    calls = landing.tmp / "calls"
    script.write_text(
        "import sys\nfrom pathlib import Path\n"
        "with Path(sys.argv[1]).open('a') as log: log.write(sys.argv[2] + '\\n')\n"
    )
    config = landing.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'check = "true"',
            f'check = "false"\nlanding_check = "{sys.executable} {script} {calls} landing"',
        )
    )
    landing.git("add", "chitty.toml")
    landing.git("commit", "--quiet", "-m", "configure landing check")
    landing.git("merge", "--ff-only", "--quiet", "main", cwd=landing.worktree)
    landing.finish_ticket()

    result = _land_pending(Repo.open(landing.root))

    assert result is not None
    assert calls.read_text() == "landing\n"
    assert not landing.worktree.exists()
