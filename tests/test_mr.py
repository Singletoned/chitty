import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.mr import (
    Ticket,
    check_description,
    check_prompt,
    draft,
    gh,
    repository,
    select_tickets,
    tickets_at,
)
from tests import examples
from tests.conftest import RunnerRepo, write_executable


@given(
    st.dictionaries(st.integers(1, 100), st.sampled_from(["done", "todo", "doing"])),
    st.dictionaries(st.integers(1, 100), st.sampled_from(["done", "todo", "doing"])),
)
def test_selection(target: dict[int, str], main: dict[int, str]) -> None:
    def make(values: dict[int, str]) -> dict[str, Ticket]:
        return {str(k): Ticket(str(k), v, str(k), None) for k, v in values.items()}

    assert {int(t.id) for t in select_tickets(make(target), make(main))} == {
        k for k, v in target.items() if v == "done" and main.get(k) != "done"
    }


@given(
    st.dictionaries(
        st.integers(1, 100), st.tuples(st.text(), st.one_of(st.none(), st.text())), min_size=1
    )
)
def test_draft(values: dict[int, tuple[str, str | None]]) -> None:
    tickets = [
        Ticket(f"TASK-{k}", "done", title, summary) for k, (title, summary) in values.items()
    ]
    title, body = draft("feature/x", tickets)
    assert title == (tickets[0].title if len(tickets) == 1 else "feature/x")
    assert body == "\n\n".join(
        f"## {t.id}: {t.title}" + (f"\n\n{t.summary}" if t.summary else "")
        for t in sorted(tickets, key=lambda t: t.id)
    )


@given(
    st.dictionaries(
        st.integers(1, 100), st.tuples(st.text(), st.one_of(st.none(), st.text())), min_size=1
    )
)
def test_check_prompt(values: dict[int, tuple[str, str | None]]) -> None:
    tickets = [
        Ticket(f"TASK-{k}", "done", title, summary) for k, (title, summary) in values.items()
    ]
    title, body = draft("feature/x", tickets)
    prompt = check_prompt(title, body, tickets)
    assert title in prompt and body in prompt
    assert all(ticket.id in prompt for ticket in tickets)


@given(
    st.one_of(
        st.just("github.com"),
        st.tuples(
            st.from_regex(r"[a-z]{0,8}", fullmatch=True),
            st.from_regex(r"[a-z]{0,8}", fullmatch=True),
        ).map(lambda parts: f"{parts[0]}gitlab{parts[1]}.com"),
        st.from_regex(r"[a-z]{1,10}\.example\.com", fullmatch=True).filter(
            lambda host: "gitlab" not in host
        ),
    ),
    st.lists(st.from_regex(r"[a-z]{1,10}", fullmatch=True), min_size=1, max_size=4),
    st.from_regex(r"[a-z]{1,10}", fullmatch=True),
    st.sampled_from(["https", "ssh", "scp"]),
    st.one_of(st.none(), st.from_regex(r"[a-z]{1,8}", fullmatch=True)),
    st.one_of(st.none(), st.integers(1, 65535)),
    st.booleans(),
)
def test_repository(
    host: str,
    groups: list[str],
    name: str,
    form: str,
    user: str | None,
    port: int | None,
    suffix: bool,
) -> None:
    path = "/".join([*groups, name])
    ending = ".git" if suffix else ""
    authority = (f"{user}@" if user and form != "https" else "") + host
    if form == "scp":
        url = f"{authority}:{path}{ending}"
    else:
        url = f"{form}://{authority}{f':{port}' if port else ''}/{path}{ending}"
    if host == "github.com" and len(groups) == 1:
        assert repository(url) == ("gh", f"github.com/{path}")
    elif host == "github.com":
        with pytest.raises(ChittyError, match="invalid GitHub repository URL"):
            repository(url)
    elif "gitlab" in host:
        web_port = f":{port}" if form == "https" and port else ""
        assert repository(url) == ("glab", f"https://{host}{web_port}/{path}")
    else:
        with pytest.raises(ChittyError, match=f"unsupported remote host: {host}"):
            repository(url)


def test_invalid_check_commands(runner: RunnerRepo) -> None:
    with pytest.raises(ChittyError, match="invalid mr_check_command"):
        check_description(runner.root, "'", "prompt")
    with pytest.raises(ChittyError, match="could not run"):
        check_description(runner.root, "missing-mr-check {prompt}", "prompt")


def test_invalid_urls() -> None:
    for url in (
        "not-a-url",
        "https://github.com/owner",
        "git@github.com:owner//repo",
        "https://gitlab.com/group//repo",
        "git@gitlab.com:project",
        "https://gitlab.com/group/repo/",
    ):
        with pytest.raises(ChittyError):
            repository(url)


def test_bad_git_tree_and_gh_error(runner: RunnerRepo) -> None:
    with pytest.raises(ChittyError, match="missing"):
        tickets_at(runner.root, "missing")
    task_id = runner.json("add", "Ticket", "-d", "Description", "-s", "todo")["id"]
    original = next((runner.root / "chitty/tasks").glob(f"{task_id}--*.md"))
    (runner.root / "chitty/tasks/not-a-ticket.md").write_text("ignored")
    (runner.root / "chitty/other.txt").write_text("ignored")
    runner.git("add", "chitty")
    runner.git("commit", "-m", "extra files")
    assert task_id in tickets_at(runner.root, "main")
    original.with_name(f"{task_id}--duplicate.md").write_text(original.read_text())
    runner.git("add", "chitty")
    runner.git("commit", "-m", "duplicate")
    with pytest.raises(ChittyError, match="duplicate ticket"):
        tickets_at(runner.root, "main")
    write_executable(runner.bindir / "gh", "#!/bin/sh\necho broken >&2\nexit 1\n")
    with pytest.raises(ChittyError, match="broken"):
        gh(runner.root, "pr", "list")


def setup_remote(runner: RunnerRepo, name: str, repo: str) -> Path:
    bare = runner.tmp / f"{name}.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    url = f"https://github.com/{repo}.git"
    runner.git("remote", "add", name, url)
    runner.git("config", f"url.{bare}.insteadOf", url)
    return bare


def stub_gh(runner: RunnerRepo) -> Path:
    log = runner.tmp / "gh.log"
    write_executable(
        runner.bindir / "gh",
        f"""#!{sys.executable}
import json, sys
from pathlib import Path
args = sys.argv[1:]
with Path({str(log)!r}).open("a") as f:
    f.write(json.dumps(args) + "\\n")
if args[:2] == ["pr", "list"]:
    print(Path({str(runner.tmp / "pulls")!r}).read_text())
elif args[:2] == ["pr", "create"]:
    print("https://github.com/acme/project/pull/1")
""",
    )
    (runner.tmp / "pulls").write_text("[]")
    return log


def remote_tip(bare: Path) -> str:
    return subprocess.run(
        ["git", "--git-dir", str(bare), "rev-parse", "refs/heads/feature/x"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def mark_done(runner: RunnerRepo, task_id: str, summary: str = "") -> None:
    path = next((runner.root / "chitty/tasks").glob(f"{task_id}--*.md"))
    text = path.read_text().replace("status: todo", "status: done")
    if summary:
        text = text.replace("## History", f"## Summary\n\n{summary}\n\n## History")
    path.write_text(text)
    runner.git("add", str(path))
    runner.git("commit", "-m", "finish ticket")


def configure_check(runner: RunnerRepo, command: str = "check-mr {prompt}") -> None:
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "format = 1", f"format = 1\nmr_check_command = {json.dumps(command)}"
        )
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure check")
    write_executable(
        runner.bindir / "check-mr",
        f"""#!{sys.executable}
import sys
print(sys.argv[1].split("Draft description:\\n", 1)[1])
""",
    )


def test_publish_and_update(runner: RunnerRepo) -> None:
    configure_check(runner)
    bare = setup_remote(runner, "origin", "acme/project")
    log = stub_gh(runner)
    common = runner.json("add", "Common", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, common)
    changed = runner.json("add", "Changed", "-d", "Description", "-s", "todo")["id"]
    runner.git("branch", "feature/x")
    (runner.root / "main-code").write_text("main")
    runner.git("add", "main-code")
    runner.git("commit", "-m", "main")
    runner.run("target", "feature/x")
    mark_done(runner, changed, "A summary")
    new = runner.json("add", "New", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, new)
    result = runner.run("mr")
    assert "https://github.com/acme/project/pull/1" in result.stdout
    assert remote_tip(bare) == runner.git("rev-parse", "feature/x").strip()
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert calls[0][:2] == ["pr", "list"] and "github.com/acme/project" in calls[0]
    assert calls[1][:2] == ["pr", "create"]
    assert calls[1][calls[1].index("--repo") + 1] == "github.com/acme/project"
    assert "feature/x" in calls[1] and "main" in calls[1]
    body = calls[1][calls[1].index("--body") + 1]
    assert changed in body and new in body and common not in body and "A summary" in body
    (runner.tmp / "pulls").write_text('[{"number": 1, "url": "https://example.test/1"}]')
    assert "https://example.test/1" in runner.run("mr").stdout
    updated_calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert updated_calls == calls + [
        calls[0],
        [
            "pr",
            "edit",
            "1",
            "--repo",
            "github.com/acme/project",
            "--title",
            "feature/x",
            "--body",
            body,
        ],
    ]
    (runner.tmp / "pulls").write_text('[{"number": 1}, {"number": 2}]')
    assert "multiple open pull requests" in runner.run("mr", exit_code=1).output
    assert [json.loads(line) for line in log.read_text().splitlines()] == updated_calls + [calls[0]]


def test_alternate_remote_and_refusals(runner: RunnerRepo) -> None:
    configure_check(runner)
    origin = setup_remote(runner, "origin", "acme/other")
    alternate = setup_remote(runner, "alternate", "acme/project")
    log = stub_gh(runner)

    def refs(bare: Path) -> str:
        return subprocess.run(
            ["git", "--git-dir", str(bare), "for-each-ref"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout

    initial_refs = (refs(origin), refs(alternate))
    assert "chitty target BRANCH" in runner.run("mr", exit_code=1).output
    assert (refs(origin), refs(alternate)) == initial_refs
    runner.run("target", "feature/x")
    assert "no completed tickets qualify" in runner.run("mr", exit_code=1).output
    assert (refs(origin), refs(alternate)) == initial_refs
    assert not log.exists()
    task_id = runner.json("add", "New", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, task_id)
    runner.git("config", "branch.feature/x.remote", "alternate")
    runner.run("mr")
    assert remote_tip(alternate) == runner.git("rev-parse", "feature/x").strip()
    assert (
        subprocess.run(
            ["git", "--git-dir", str(origin), "rev-parse", "--verify", "refs/heads/feature/x"],
            capture_output=True,
            check=False,
        ).returncode
        != 0
    )
    assert all(
        "github.com/acme/project" in json.loads(line) for line in log.read_text().splitlines()
    )
    url = "https://bitbucket.org/acme/project.git"
    runner.git("remote", "set-url", "alternate", url)
    runner.git("config", f"url.{alternate}.insteadOf", url)
    (runner.root / "more-code").write_text("advance target")
    runner.git("add", "more-code")
    runner.git("commit", "-m", "advance target")
    before_refs = (refs(origin), refs(alternate))
    assert remote_tip(alternate) != runner.git("rev-parse", "feature/x").strip()
    before = log.read_text()
    assert "unsupported remote host: bitbucket.org" in runner.run("mr", exit_code=1).output
    assert log.read_text() == before
    assert (refs(origin), refs(alternate)) == before_refs


def test_publish_gitlab(runner: RunnerRepo) -> None:
    configure_check(runner)
    bare = runner.tmp / "gitlab.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    url = "https://gitlab.example.com/acme/team/project.git"
    repo = url.removesuffix(".git")
    runner.git("remote", "add", "origin", url)
    runner.git("config", f"url.{bare}.insteadOf", url)
    gh_log = stub_gh(runner)
    log = runner.tmp / "glab.log"
    pulls = runner.tmp / "gitlab-pulls"
    pulls.write_text("[]")
    write_executable(
        runner.bindir / "glab",
        f"""#!{sys.executable}
import json, sys
from pathlib import Path
args = sys.argv[1:]
with Path({str(log)!r}).open("a") as f:
    f.write(json.dumps(args) + "\\n")
if args[:2] == ["mr", "list"]:
    print(Path({str(pulls)!r}).read_text())
elif args[:2] == ["mr", "create"]:
    print("Creating merge request\\n!1 Title (feature/x)\\nhttps://gitlab.example.com/acme/team/project/-/merge_requests/1")
""",
    )
    runner.run("target", "feature/x")
    task = runner.json("add", "New", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, task, "Summary")
    result = runner.run("mr")
    assert result.stdout.strip() == repo + "/-/merge_requests/1"
    assert remote_tip(bare) == runner.git("rev-parse", "feature/x").strip()
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    body = f"## {task}: New\n\nSummary"
    listing = [
        "mr",
        "list",
        "--repo",
        repo,
        "--source-branch",
        "feature/x",
        "--target-branch",
        "main",
        "-F",
        "json",
    ]
    assert calls == [
        listing,
        [
            "mr",
            "create",
            "--repo",
            repo,
            "--source-branch",
            "feature/x",
            "--target-branch",
            "main",
            "--title",
            "New",
            "--description",
            body,
            "--yes",
        ],
    ]
    pulls.write_text('[{"iid": 7, "web_url": "https://example.test/7"}]')
    assert runner.run("mr").stdout.strip() == "https://example.test/7"
    updated = calls + [
        listing,
        ["mr", "update", "7", "--repo", repo, "--title", "New", "--description", body],
    ]
    assert [json.loads(line) for line in log.read_text().splitlines()] == updated
    pulls.write_text('[{"iid": 1}, {"iid": 2}]')
    assert "multiple open" in runner.run("mr", exit_code=1).output
    assert [json.loads(line) for line in log.read_text().splitlines()] == updated + [listing]
    write_executable(runner.bindir / "glab", "#!/bin/sh\necho glab-broken >&2\nexit 1\n")
    assert "glab-broken" in runner.run("mr", exit_code=1).output
    assert not gh_log.exists()


def setup_stripped_remote(runner: RunnerRepo) -> Path:
    configure_check(runner)
    bare = setup_remote(runner, "origin", "acme/project")
    tree = runner.git("mktree").strip()
    base = runner.git("commit-tree", tree, "-m", "upstream").strip()
    setup_tree = runner.git("rev-parse", "HEAD^{tree}").strip()
    setup = runner.git("commit-tree", setup_tree, "-p", base, "-m", "setup").strip()
    runner.git("reset", "--hard", setup)
    runner.git("push", "origin", f"{base}:refs/heads/main")
    config = runner.root / "chitty.toml"
    config.write_text("push_tickets = false\n" + config.read_text())
    (runner.root / "AGENTS.md").write_text(
        "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->\n"
        "\n## Chitty\n\n<!-- chitty:end -->\n"
    )
    (runner.root / "CLAUDE.md").symlink_to("AGENTS.md")
    (runner.root / ".gitignore").write_text(".worktrees/\n")
    runner.git("add", "-A")
    runner.git("commit", "-m", "configure")
    return bare


def test_publish_stripped_history(runner: RunnerRepo) -> None:
    bare = setup_stripped_remote(runner)
    stub_gh(runner)
    runner.run("target", "feature/x")
    (runner.root / "code").write_text("one")
    runner.git("add", "code")
    runner.git("commit", "-m", "first code")
    first = runner.git("rev-parse", "HEAD").strip()
    task = runner.json("add", "New", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, task)
    (runner.root / "code").write_text("two")
    (runner.root / "chitty" / "extra").write_text("ticket")
    runner.git("add", "code", "chitty")
    runner.git("commit", "-m", "second code")
    local = runner.git("rev-parse", "HEAD").strip()
    runner.run("mr")
    tip = remote_tip(bare)
    assert runner.git("rev-parse", "HEAD").strip() == local
    assert runner.git("log", "--format=%s", f"origin/main..{tip}").splitlines() == [
        "second code",
        "first code",
    ]
    assert runner.git("ls-tree", "--name-only", tip).splitlines() == ["code"]
    for source, copy in ((local, tip), (first, f"{tip}^")):
        assert runner.git("show", "-s", "--format=%an <%ae> %aI %cn <%ce> %cI", copy) == (
            runner.git("show", "-s", "--format=%an <%ae> %aI %cn <%ce> %cI", source)
        )
    runner.run("mr")
    assert remote_tip(bare) == tip
    (runner.root / "code").write_text("three")
    runner.git("add", "code")
    runner.git("commit", "-m", "third code")
    upstream = runner.git(
        "commit-tree", runner.git("mktree").strip(), "-p", "origin/main", "-m", "upstream change"
    ).strip()
    runner.git("push", "origin", f"{upstream}:refs/heads/main")
    runner.run("mr")
    runner.git("merge-base", "--is-ancestor", tip, remote_tip(bare))


def test_stripped_refuses_missing_base_and_merge(runner: RunnerRepo) -> None:
    bare = setup_stripped_remote(runner)
    log = stub_gh(runner)
    runner.run("target", "feature/x")
    task = runner.json("add", "New", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, task)
    subprocess.run(
        ["git", "--git-dir", str(bare), "update-ref", "-d", "refs/heads/main"], check=True
    )
    assert "main" in runner.run("mr", exit_code=1).output
    assert not subprocess.run(
        ["git", "--git-dir", str(bare), "for-each-ref"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert not log.exists()
    runner.git("push", "origin", "refs/remotes/origin/main:refs/heads/main")
    runner.git("branch", "side")
    (runner.root / "code").write_text("target")
    runner.git("add", "code")
    runner.git("commit", "-m", "target")
    runner.git("checkout", "side")
    (runner.root / "other").write_text("side")
    runner.git("add", "other")
    runner.git("commit", "-m", "side")
    runner.git("checkout", "feature/x")
    runner.git("merge", "--no-ff", "side", "-m", "merge")
    before = subprocess.run(
        ["git", "--git-dir", str(bare), "for-each-ref"], capture_output=True, text=True, check=True
    ).stdout
    assert "merge commit" in runner.run("mr", exit_code=1).output
    assert (
        subprocess.run(
            ["git", "--git-dir", str(bare), "for-each-ref"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        == before
    )
    assert not log.exists()


@given(
    st.text(
        alphabet=st.characters(blacklist_characters="\r", blacklist_categories=("Cs",)),
        max_size=80,
    )
)
def test_strip_init_text(text: str) -> None:
    from chitty.mr_copy import strip_additions
    from chitty.store import _managed_agents

    original = text.rstrip("\n") + "\n" if text.strip() else ""
    if "## Chitty" in original or "<!-- chitty:" in original:
        return
    installed = _managed_agents(original, Path("AGENTS.md"), "tickets")
    assert strip_additions("AGENTS.md", installed) == (original or None)
    if ".worktrees/" not in original.splitlines():
        assert strip_additions(".gitignore", original + ".worktrees/\n") == (original or None)


@settings(max_examples=examples(15), deadline=None)
@given(
    st.lists(
        st.tuples(
            st.integers(0, 2), st.integers(0, 2), st.booleans(), st.booleans(), st.booleans()
        ),
        min_size=1,
        max_size=6,
    )
)
def test_stripped_copy_linear_history(changes: list[tuple[int, int, bool, bool, bool]]) -> None:
    from chitty.mr_copy import stripped_copy
    from chitty.store import _managed_agents

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)

        def git(*args: str) -> str:
            return subprocess.run(
                ["git", *args], cwd=root, check=True, capture_output=True, text=True
            ).stdout.strip()

        git("init", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        git("commit", "--allow-empty", "-m", "base")
        base = git("rev-parse", "HEAD")
        previous = base
        for index, (code, ticket, config, agents, ignore) in enumerate(changes):
            (root / "code").write_text(str(code))
            (root / "chitty").mkdir(exist_ok=True)
            (root / "chitty" / "task").write_text(str(ticket))
            (root / "chitty.toml").write_text(str(config))
            (root / "AGENTS.md").write_text(
                _managed_agents("Existing\n", root / "AGENTS.md", "tickets")
                if agents
                else "Existing\n"
            )
            (root / ".gitignore").write_text("ignored\n" + (".worktrees/\n" if ignore else ""))
            git("add", "-A")
            git("commit", "--allow-empty", "-m", f"change {index}")
            target = git("rev-parse", "HEAD")
            copied = stripped_copy(root, target, base)
            assert stripped_copy(root, target, base) == copied
            assert git("merge-base", "--is-ancestor", previous, copied) == ""
            assert git("ls-tree", "--name-only", copied).splitlines() == [
                ".gitignore",
                "AGENTS.md",
                "code",
            ]
            expected = index == 0 or code != changes[index - 1][0]
            assert (copied != previous) == expected
            previous = copied


def test_strip_edges_and_copy_unchanged(runner: RunnerRepo) -> None:
    from chitty.mr_copy import strip_additions, stripped_copy
    from chitty.store import GUIDE_BEGIN, GUIDE_END

    assert strip_additions("other", "content") == "content"
    assert strip_additions("AGENTS.md", GUIDE_BEGIN + "\n" + GUIDE_END) is None
    with pytest.raises(ChittyError, match="markers"):
        strip_additions("AGENTS.md", GUIDE_BEGIN)
    base = runner.git("rev-parse", "HEAD").strip()
    assert stripped_copy(runner.root, base, base) == base
    with pytest.raises(ChittyError):
        stripped_copy(runner.root, "missing", base)


def test_checked_description_create_and_edit(runner: RunnerRepo) -> None:
    configure_check(runner)
    bare = setup_remote(runner, "origin", "acme/project")
    log = stub_gh(runner)
    check_log = runner.tmp / "check.jsonl"
    write_executable(
        runner.bindir / "check-mr",
        f"""#!{sys.executable}
import json, os, sys
from pathlib import Path
with Path({str(check_log)!r}).open("a") as f:
    record = [sys.argv[1:], os.getcwd(), os.environ.get("CHITTY_READ_ONLY"), sys.stdin.read()]
    f.write(json.dumps(record) + "\\n")
print("  checked description  ")
""",
    )
    runner.run("target", "feature/x")
    first = runner.json("add", "First", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, first, "Summary text")
    second = runner.json("add", "Second", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, second)
    runner.run("mr")
    assert remote_tip(bare) == runner.git("rev-parse", "feature/x").strip()
    (runner.tmp / "pulls").write_text('[{"number": 1, "url": "https://example.test/1"}]')
    runner.run("mr")
    records = [json.loads(line) for line in check_log.read_text().splitlines()]
    assert len(records) == 2
    for args, cwd, readonly, stdin in records:
        assert len(args) == 1
        assert first in args[0] and second in args[0]
        assert f"## {first}: First\n\nSummary text" in args[0]
        assert f"## {second}: Second" in args[0]
        assert (cwd, readonly, stdin) == (str(runner.root), "1", "")
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    for call, action in ((calls[1], "create"), (calls[3], "edit")):
        assert call[:2] == ["pr", action]
        assert call[call.index("--title") + 1] == "feature/x"
        assert call[call.index("--body") + 1] == "checked description"


@pytest.mark.parametrize(
    "command", [None, "check-mr", "check-mr {prompt} fail", "check-mr {prompt} empty"]
)
def test_check_refuses_before_push(runner: RunnerRepo, command: str | None) -> None:
    if command is not None:
        configure_check(runner, command)
        write_executable(
            runner.bindir / "check-mr",
            '#!/bin/sh\nif [ "$2" = fail ]; then exit 7; fi\nprintf "   \\\n"\n',
        )
    bare = setup_remote(runner, "origin", "acme/project")
    log = stub_gh(runner)
    runner.run("target", "feature/x")
    ticket = runner.json("add", "First", "-d", "Description", "-s", "todo")["id"]
    mark_done(runner, ticket)
    result = runner.run("mr", exit_code=1)
    assert "mr_check_command" in result.output
    assert "pi -p {prompt}" in result.output
    assert not log.exists()
    refs = subprocess.run(
        ["git", "--git-dir", str(bare), "for-each-ref"], capture_output=True, text=True, check=True
    )
    assert not refs.stdout
