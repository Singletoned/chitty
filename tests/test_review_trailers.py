from hypothesis import given
from hypothesis import strategies as st

from chitty.git import Commit, commits_missing_trailer
from chitty.ids import TaskId
from chitty.store import Edit, Repo
from tests.conftest import ReviewMergeRepo


@given(
    st.lists(
        st.tuples(
            st.booleans(),
            st.lists(
                st.lists(
                    st.tuples(
                        st.sampled_from(("Task: TASK-1", "Task: TASK-2", "Other: value", "text")),
                        st.sampled_from(("", " ", "  ", "\t")),
                        st.sampled_from(("", " ", "  ", "\t")),
                    ),
                    max_size=3,
                ),
                max_size=4,
            ),
        ),
        max_size=20,
    )
)
def test_missing_trailers(samples):
    """`commits_missing_trailer` flags non-Chitty commits whose last paragraph lacks the exact
    `Task:` trailer, whatever the whitespace, so landing adds each missing trailer.
    """
    commits = []
    expected = []
    for index, (chitty, paragraphs) in enumerate(samples):
        subject = "chitty: generated" if chitty else "Fix"
        message = subject
        for paragraph in paragraphs:
            message += "\n\n" + "\n".join(
                f"{before}{line}{after}" for line, before, after in paragraph
            )
        message += "\n\n" * (index % 3)
        commit = Commit(str(index), message)
        commits.append(commit)
        last_paragraph = paragraphs
        while last_paragraph and not any(line.strip() for line, _, _ in last_paragraph[-1]):
            last_paragraph = last_paragraph[:-1]
        has_trailer = bool(last_paragraph) and any(
            line.strip() == "Task: TASK-1" for line, _, _ in last_paragraph[-1]
        )
        if not chitty and not has_trailer:
            expected.append(commit)
    assert commits_missing_trailer(commits, TaskId.parse("TASK-1")) == expected


def test_examples(subtests):
    """A `Task:` line counts only as a trailer in the last paragraph and for the exact ID, so
    `TASK-10` never passes for `TASK-1`.
    """
    messages = (
        ("Task: TASK-1", True),
        ("Fix\n\nTask: TASK-1", False),
        ("Fix\n\nTask: TASK-1\n\nMore text", True),
        ("Fix\n\nTask: TASK-10", True),
    )
    for message, missing in messages:
        with subtests.test(message=message):
            result = commits_missing_trailer([Commit("sha", message)], TaskId.parse("TASK-1"))
            assert bool(result) == missing


def test_review_entry_does_not_require_trailer(review_repo: ReviewMergeRepo):
    """Moving to review accepts commits without a `Task:` trailer, since landing adds the trailers
    itself.
    """
    review_repo.git("switch", "--quiet", "-c", "task-1")
    review_repo.run("edit", "1", "-s", "doing")
    (review_repo.root / "x").write_text("x\n")
    review_repo.git("add", "x")
    review_repo.git("commit", "--quiet", "-m", "Add x")
    review_repo.run("edit", "1", "-s", "review")
    repo = Repo.open(review_repo.root)
    assert repo.find(repo.resolve("1")).task.frontmatter.status == "review"


def test_skip_current_version_bypasses_gate(review_repo: ReviewMergeRepo):
    """A runner edit with `skip_current_version` moves untrailed work to review."""
    review_repo.git("switch", "--quiet", "-c", "task-1")
    (review_repo.root / "untrailed").write_text("work\n")
    review_repo.git("add", "untrailed")
    review_repo.git("commit", "--quiet", "-m", "No trailer")
    repo = Repo.open(review_repo.root)
    repo.edit(repo.resolve("1"), Edit(status="review", skip_current_version=True))
    updated = Repo.open(review_repo.root)
    assert updated.find(updated.resolve("1")).task.frontmatter.status == "review"


def test_review_to_done_does_not_gate(review_repo: ReviewMergeRepo):
    """Passing a review is not blocked by commits that lack a `Task:` trailer."""
    review_repo.git("switch", "--quiet", "-c", "task-1")
    review_repo.run("edit", "1", "-s", "doing")
    repo = Repo.open(review_repo.root)
    repo.edit(repo.resolve("1"), Edit(status="review", skip_current_version=True))
    (review_repo.root / "extra").write_text("extra\n")
    review_repo.git("add", "extra")
    review_repo.git("commit", "--quiet", "-m", "No trailer")
    repo = Repo.open(review_repo.root)
    repo.edit(
        repo.resolve("1"),
        Edit(
            status="done",
            note="Reviewed: no trailer gate applies on completion.",
            override_review_independence=True,
        ),
    )
