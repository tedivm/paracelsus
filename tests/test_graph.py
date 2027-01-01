import pytest

from paracelsus.config import Layouts
from paracelsus.graph import get_graph_string

from .utils import mermaid_assert


@pytest.mark.parametrize("column_sort_arg", ["key-based", "preserve-order"])
def test_get_graph_string(column_sort_arg, package_path):
    graph_string = get_graph_string(
        base_class_path="example.base:Base",
        import_module=["example.models"],
        include_tables=set(),
        exclude_tables=set(),
        python_dir=[package_path],
        format="mermaid",
        column_sort=column_sort_arg,
    )
    mermaid_assert(graph_string)


def test_get_graph_string_with_exclude(package_path):
    """Excluding tables removes them from the graph string."""
    graph_string = get_graph_string(
        base_class_path="example.base:Base",
        import_module=["example.models"],
        include_tables=set(),
        exclude_tables={"comments"},
        python_dir=[package_path],
        column_sort="key-based",
        format="mermaid",
    )
    assert "comments {" not in graph_string
    assert "posts {" in graph_string
    assert "users {" in graph_string
    assert "users ||--o{ posts" in graph_string

    # Excluding a table to which another table holds a foreign key will raise an error.
    graph_string = get_graph_string(
        base_class_path="example.base:Base",
        import_module=["example.models"],
        include_tables=set(),
        exclude_tables={"users", "comments"},
        python_dir=[package_path],
        format="mermaid",
        column_sort="key-based",
    )
    assert "posts {" in graph_string
    assert "users ||--o{ posts" not in graph_string


def test_get_graph_string_with_include(package_path):
    """Excluding tables keeps them in the graph string."""
    graph_string = get_graph_string(
        base_class_path="example.base:Base",
        import_module=["example.models"],
        include_tables={"users", "posts"},
        exclude_tables=set(),
        python_dir=[package_path],
        column_sort="key-based",
        format="mermaid",
    )
    assert "comments {" not in graph_string
    assert "posts {" in graph_string
    assert "users {" in graph_string
    assert "users ||--o{ posts" in graph_string

    # Including a table that holds a foreign key to a non-existing table will keep
    # the table but skip the connection.
    graph_string = get_graph_string(
        base_class_path="example.base:Base",
        import_module=["example.models"],
        include_tables={"posts"},
        exclude_tables=set(),
        python_dir=[package_path],
        column_sort="key-based",
        format="mermaid",
    )
    assert "posts {" in graph_string
    assert "users ||--o{ posts" not in graph_string


def test_get_graph_string_from_metadata(package_path):
    """A target pointing directly at a MetaData object (SQLAlchemy Core) is used as-is."""
    graph_string = get_graph_string(
        base_class_path="example.core:metadata",
        import_module=[],
        include_tables=set(),
        exclude_tables=set(),
        python_dir=[package_path],
        format="mermaid",
        column_sort="key-based",
    )
    mermaid_assert(graph_string)


def test_get_graph_string_dbml(package_path):
    graph_string = get_graph_string(
        base_class_path="example.base:Base",
        import_module=["example.models"],
        include_tables=set(),
        exclude_tables=set(),
        python_dir=[package_path],
        format="dbml",
        column_sort="key-based",
    )
    assert "Table users {" in graph_string
    assert "Ref: posts.author > users.id" in graph_string


def test_get_graph_string_with_schema(package_path):
    """Schema-qualified foreign keys resolve to the correct tables (issue #58)."""
    mermaid = get_graph_string(
        base_class_path="example.schema:Base",
        import_module=["example.schema"],
        include_tables=set(),
        exclude_tables=set(),
        python_dir=[package_path],
        format="mermaid",
        column_sort="key-based",
    )
    assert "foo ||--o{ bar : foo_id" in mermaid

    dot = get_graph_string(
        base_class_path="example.schema:Base",
        import_module=["example.schema"],
        include_tables=set(),
        exclude_tables=set(),
        python_dir=[package_path],
        format="dot",
        column_sort="key-based",
    )
    assert "foo -- bar" in dot
    assert "arrowhead=crowodot" in dot
    assert "arrowtail=teetee" in dot


def test_get_graph_string_default_max_enum_members(package_path):
    """The low-level helper uses the documented default of three enum values."""
    graph_string = get_graph_string(
        base_class_path="example.enums:metadata",
        import_module=[],
        include_tables=set(),
        exclude_tables=set(),
        python_dir=[package_path],
        format="mermaid",
        column_sort="key-based",
    )
    assert 'ENUM status "values: draft, review, ..., archived"' in graph_string


@pytest.mark.parametrize("layout_arg", ["dagre", "elk"])
def test_get_graph_string_with_layout(layout_arg, package_path):
    graph_string = get_graph_string(
        base_class_path="example.base:Base",
        import_module=["example.models"],
        include_tables=set(),
        exclude_tables=set(),
        python_dir=[package_path],
        format="mermaid",
        column_sort="key-based",
        layout=Layouts(layout_arg),
    )
    mermaid_assert(graph_string)
