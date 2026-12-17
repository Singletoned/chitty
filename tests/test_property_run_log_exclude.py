from hypothesis import given
from hypothesis import strategies as st

from chitty.commands import RUN_LOG_EXCLUDE, with_exclude_line

LINES = st.one_of(
    st.text(alphabet=st.characters(blacklist_characters="\n")),
    st.sampled_from((RUN_LOG_EXCLUDE, "/tmp/", "/.chitty", ".chitty/", "# comment")),
)


@given(lines=st.lists(LINES), trailing=st.booleans(), missing=st.booleans())
def test_exclude_line_is_unique_and_idempotent(lines, trailing, missing):
    """Updating Git's exclude file keeps one run-log line and every other line in order, and a
    second update changes nothing, so repeated runs never bloat or clobber the file.
    """
    text = None if missing else "\n".join(lines) + ("\n" if trailing else "")
    result = with_exclude_line(text, RUN_LOG_EXCLUDE)
    result_lines = result.split("\n")[:-1]
    source_lines = [] if text is None or text == "" else text.split("\n")
    if source_lines and source_lines[-1] == "":
        source_lines.pop()
    expected = [line for line in source_lines if line != RUN_LOG_EXCLUDE]
    assert result.endswith("\n")
    assert result_lines.count(RUN_LOG_EXCLUDE) == 1
    assert [line for line in result_lines if line != RUN_LOG_EXCLUDE] == expected
    assert with_exclude_line(result, RUN_LOG_EXCLUDE) == result


@given(lines=st.lists(LINES), trailing=st.booleans(), missing=st.booleans())
def test_tmp_exclude_line_is_unique_and_idempotent(lines, trailing, missing):
    text = None if missing else "\n".join(lines) + ("\n" if trailing else "")
    result = with_exclude_line(text, "/tmp/")
    source_lines = [] if text is None or text == "" else text.split("\n")
    if source_lines and source_lines[-1] == "":
        source_lines.pop()
    result_lines = result.split("\n")[:-1]
    assert result.endswith("\n")
    assert result_lines.count("/tmp/") == 1
    assert [line for line in result_lines if line != "/tmp/"] == [
        line for line in source_lines if line != "/tmp/"
    ]
    assert with_exclude_line(result, "/tmp/") == result
