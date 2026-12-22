from chitty.selection import needs_human


def test_unowned_todo_does_not_need_human():
    assert not needs_human("todo", None)
