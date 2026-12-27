def mermaid_assert(output: str) -> None:
    assert "users {" in output
    assert "posts {" in output
    assert "comments {" in output

    assert "users ||--o{ posts : author" in output
    assert "posts |o--o{ comments : post" in output
    assert "users ||--o{ comments : author" in output

    assert "CHAR(32) author FK" in output
    assert 'CHAR(32) post FK "nullable"' in output
    assert 'BOOLEAN live "True if post is published,nullable"' in output
    assert "DATETIME created" in output

    trailing_newline_assert(output)


def dot_assert(output: str) -> None:
    assert '<tr><td colspan="3" bgcolor="lightblue"><b>users</b></td></tr>' in output
    assert '<tr><td colspan="3" bgcolor="lightblue"><b>posts</b></td></tr>' in output
    assert '<tr><td colspan="3" bgcolor="lightblue"><b>comments</b></td></tr>' in output

    # Check for edge relationships with flexible attribute ordering
    _assert_dot_edge(output, "users", "posts", "author", "crowodot", "teetee")
    _assert_dot_edge(output, "posts", "comments", "post", "crowodot", "teeodot")
    _assert_dot_edge(output, "users", "comments", "author", "crowodot", "teetee")

    assert '<tr><td align="left">CHAR(32)</td><td align="left">author</td><td>Foreign Key</td></tr>' in output
    assert '<tr><td align="left">CHAR(32)</td><td align="left">post</td><td>Foreign Key</td></tr>' in output
    assert '<tr><td align="left">DATETIME</td><td align="left">created</td><td></td></tr>' in output


def _assert_dot_edge(
    output: str,
    left_table: str,
    right_table: str,
    label: str,
    arrowhead: str,
    arrowtail: str,
) -> None:
    """Assert that a dot edge exists with the expected attributes, regardless of order."""
    import re

    # Match edge lines with flexible whitespace and attribute ordering
    pattern = rf"{left_table}\s+--\s+{right_table}\s+\[(.*?)\];"
    matches = list(re.finditer(pattern, output))

    assert matches, f"Edge '{left_table} -- {right_table}' not found in output"

    for match in matches:
        attributes = match.group(1)
        label_match = re.search(r'\blabel=(?:"([^"]*)"|([^,\s]+))', attributes)
        edge_label = (label_match.group(1) or label_match.group(2)) if label_match else None
        if (
            edge_label == label
            and "dir=both" in attributes
            and f"arrowhead={arrowhead}" in attributes
            and f"arrowtail={arrowtail}" in attributes
        ):
            trailing_newline_assert(output)
            return

    edge_attributes = [match.group(1) for match in matches]
    assert False, (
        f"Edge '{left_table} -- {right_table}' with label={label}, arrowhead={arrowhead}, "
        f"arrowtail={arrowtail} not found in: {edge_attributes}"
    )


def trailing_newline_assert(output: str) -> None:
    """
    Check that the output ends with a single newline.
    This reduces end user linter rewrites,
    e.g. from pre-commit's end-of-file-fixer hook.
    """
    assert output.endswith("\n")
    assert not output.endswith("\n\n")
