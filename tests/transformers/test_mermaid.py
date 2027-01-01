import sqlalchemy
from sqlalchemy import Column, Enum, MetaData, Table
from sqlalchemy.types import DOUBLE_PRECISION

from paracelsus.config import Layouts
from paracelsus.transformers.mermaid import Mermaid, sanitize_type_for_mermaid

from ..utils import mermaid_assert


def test_mermaid(metaclass):
    mermaid = Mermaid(metaclass=metaclass, column_sort="key-based")
    graph_string = str(mermaid)
    mermaid_assert(graph_string)


def test_mermaid_column_sort_preserve_order(metaclass, mermaid_full_string_preseve_column_sort):
    mermaid = Mermaid(metaclass=metaclass, column_sort="preserve-order")
    assert str(mermaid) == mermaid_full_string_preseve_column_sort


def test_mermaid_keep_comments(metaclass):
    mermaid = Mermaid(metaclass=metaclass, column_sort="key-based", omit_comments=False)
    assert "True if post is published" in str(mermaid)


def test_mermaid_omit_comments(metaclass):
    mermaid = Mermaid(metaclass=metaclass, column_sort="key-based", omit_comments=True)
    assert "True if post is published" not in str(mermaid)


def test_mermaid_enum_values_present():
    metadata = MetaData()
    status_enum = Enum("draft", "published", "archived", name="status_enum")
    table = Table(
        "post",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("status", status_enum, nullable=True),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based", max_enum_members=10)
    status_column = table.columns["status"]
    column_str = mermaid._column(status_column)

    assert "values: draft, published, archived" in column_str


def test_mermaid_enum_values_hidden_when_max_zero():
    metadata = MetaData()
    status_enum = Enum("draft", "published", "archived", name="status_enum")
    table = Table(
        "post",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("status", status_enum, nullable=True),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based", max_enum_members=0, layout=None)
    status_column = table.columns["status"]
    column_str = mermaid._column(status_column)

    assert "values:" not in column_str
    assert "ENUM status" in column_str


def test_mermaid_enum_values_limited():
    metadata = MetaData()
    status_enum = Enum("draft", "published", "archived", "deleted", "review", name="status_enum")
    table = Table(
        "post",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("status", status_enum, nullable=True),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based", max_enum_members=3, layout=None)
    status_column = table.columns["status"]
    column_str = mermaid._column(status_column)

    assert "values: draft, published, ..., review" in column_str
    assert "archived" not in column_str
    assert "deleted" not in column_str


def test_mermaid_enum_values_default_limit():
    metadata = MetaData()
    status_enum = Enum("draft", "review", "published", "archived", name="status_enum")
    table = Table("post", metadata, Column("status", status_enum, nullable=False))
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based")

    assert mermaid._column(table.columns["status"]) == '    ENUM status "values: draft, review, ..., archived"\n'


def test_mermaid_enum_values_limited_to_one():
    metadata = MetaData()
    status_enum = Enum("draft", "published", "archived", name="status_enum")
    table = Table("post", metadata, Column("status", status_enum, nullable=False))
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based", max_enum_members=1)

    assert mermaid._column(table.columns["status"]) == '    ENUM status "values: ..., archived"\n'


def test_mermaid_with_no_layout(metaclass, mermaid_full_string_with_no_layout):
    mermaid = Mermaid(metaclass=metaclass, column_sort="preserve-order", layout=None)
    assert str(mermaid) == mermaid_full_string_with_no_layout


def test_mermaid_with_dagre_layout(metaclass, mermaid_full_string_with_dagre_layout):
    mermaid = Mermaid(metaclass=metaclass, column_sort="preserve-order", layout=Layouts.dagre)
    assert str(mermaid) == mermaid_full_string_with_dagre_layout


def test_mermaid_with_elk_layout(metaclass, mermaid_full_string_with_elk_layout):
    mermaid = Mermaid(metaclass=metaclass, column_sort="preserve-order", layout=Layouts.elk)
    assert str(mermaid) == mermaid_full_string_with_elk_layout


def test_mermaid_numeric_type_with_parameters():
    """Test that NUMERIC types with parameters are sanitized correctly (issue #51)."""
    metadata = MetaData()
    table = Table(
        "product",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("price", sqlalchemy.Numeric(10, 2), nullable=False),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based")
    price_column = table.columns["price"]
    column_str = mermaid._column(price_column)

    # Should use hyphen instead of comma
    assert "NUMERIC(10-2)" in column_str
    assert "NUMERIC(10, 2)" not in column_str


def test_mermaid_decimal_type_with_parameters():
    """Test that DECIMAL types with parameters are sanitized correctly (issue #51)."""
    metadata = MetaData()
    table = Table(
        "account",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("balance", sqlalchemy.DECIMAL(8, 3), nullable=False),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based")
    balance_column = table.columns["balance"]
    column_str = mermaid._column(balance_column)

    # Should use hyphen instead of comma
    assert "DECIMAL(8-3)" in column_str
    assert "DECIMAL(8, 3)" not in column_str


def test_mermaid_types_without_parameters_unchanged():
    """Test that types without parameters are not affected by sanitization."""
    metadata = MetaData()
    table = Table(
        "user",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("name", sqlalchemy.String(100), nullable=False),
        Column("active", sqlalchemy.Boolean, nullable=False),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based")

    # String(100) has parentheses but no comma - should be unchanged
    name_column = table.columns["name"]
    name_str = mermaid._column(name_column)
    assert "VARCHAR(100)" in name_str or "STRING(100)" in name_str

    # Boolean has no parameters - should be unchanged
    active_column = table.columns["active"]
    active_str = mermaid._column(active_column)
    assert "BOOLEAN" in active_str or "BOOL" in active_str


def test_mermaid_custom_delimiter():
    """Test using a custom delimiter instead of hyphen."""
    metadata = MetaData()
    table = Table(
        "product",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("price", sqlalchemy.Numeric(10, 2), nullable=False),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based", type_parameter_delimiter="_")
    price_column = table.columns["price"]
    column_str = mermaid._column(price_column)

    # Should use underscore instead of comma
    assert "NUMERIC(10_2)" in column_str
    assert "NUMERIC(10-2)" not in column_str
    assert "NUMERIC(10, 2)" not in column_str


def test_mermaid_invalid_delimiter_with_comma():
    """Test that delimiter containing comma raises ValueError."""
    metadata = MetaData()
    try:
        Mermaid(metaclass=metadata, column_sort="key-based", type_parameter_delimiter=",")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "cannot contain commas or spaces" in str(e)


def test_mermaid_invalid_delimiter_with_space():
    """Test that delimiter containing space raises ValueError."""
    metadata = MetaData()
    try:
        Mermaid(metaclass=metadata, column_sort="key-based", type_parameter_delimiter=" ")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "cannot contain commas or spaces" in str(e)


def test_mermaid_invalid_delimiter_with_comma_and_space():
    """Test that delimiter containing comma and space raises ValueError."""
    metadata = MetaData()
    try:
        Mermaid(metaclass=metadata, column_sort="key-based", type_parameter_delimiter=", ")
        assert False, "Should have raised ValueError"
    except ValueError as e:
        assert "cannot contain commas or spaces" in str(e)


def test_mermaid_double_precision_type():
    """Test that multi-word types are sanitized for Mermaid compatibility (issue #64)."""
    metadata = MetaData()
    table = Table(
        "measurement",
        metadata,
        Column("id", sqlalchemy.Integer, primary_key=True),
        Column("value", DOUBLE_PRECISION(), nullable=True),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based")
    column_str = mermaid._column(table.columns["value"])

    assert "DOUBLE-PRECISION value" in column_str
    assert "DOUBLE PRECISION" not in column_str


def test_sanitize_type_for_mermaid_replaces_commas_and_whitespace():
    assert sanitize_type_for_mermaid("NUMERIC(10, 2)") == "NUMERIC(10-2)"
    assert sanitize_type_for_mermaid("DOUBLE PRECISION") == "DOUBLE-PRECISION"
    assert sanitize_type_for_mermaid("TIMESTAMP WITH TIME ZONE") == "TIMESTAMP-WITH-TIME-ZONE"
    assert sanitize_type_for_mermaid("DOUBLE PRECISION", "_") == "DOUBLE_PRECISION"
    assert sanitize_type_for_mermaid('VARCHAR(5) COLLATE "de_DE"') == "VARCHAR(5)-COLLATE-de_DE"
    assert sanitize_type_for_mermaid('VARCHAR(5) COLLATE "de_DE"', "_") == "VARCHAR(5)_COLLATE_de_DE"


def test_mermaid_relationship_cardinalities():
    """Relationship markers reflect foreign-key nullability and uniqueness (issue #61)."""
    metadata = MetaData()
    Table("users", metadata, Column("id", sqlalchemy.Uuid, primary_key=True))
    Table(
        "posts",
        metadata,
        Column("id", sqlalchemy.Uuid, primary_key=True),
        Column("required", sqlalchemy.Uuid, sqlalchemy.ForeignKey("users.id"), nullable=False),
        Column("optional", sqlalchemy.Uuid, sqlalchemy.ForeignKey("users.id"), nullable=True),
        Column("requnique", sqlalchemy.Uuid, sqlalchemy.ForeignKey("users.id"), nullable=False, unique=True),
        Column("optunique", sqlalchemy.Uuid, sqlalchemy.ForeignKey("users.id"), nullable=True, unique=True),
    )
    Table("groups", metadata, Column("id", sqlalchemy.Uuid, primary_key=True), Column("slug", sqlalchemy.String))
    Table(
        "memberships",
        metadata,
        Column("id", sqlalchemy.Uuid, primary_key=True),
        Column("group_slug", sqlalchemy.String, sqlalchemy.ForeignKey("groups.slug"), nullable=False),
        Column("optional_group_slug", sqlalchemy.String, sqlalchemy.ForeignKey("groups.slug"), nullable=True),
    )

    output = str(Mermaid(metaclass=metadata, column_sort="key-based"))

    assert "users ||--o{ posts : required" in output
    assert "users |o--o{ posts : optional" in output
    assert "users ||--o| posts : requnique" in output
    assert "users |o--o| posts : optunique" in output
    assert "groups }|--o{ memberships : group_slug" in output
    assert "groups }o--o{ memberships : optional_group_slug" in output


def test_mermaid_composite_foreign_key(composite_foreign_key_metadata):
    """A composite foreign key is judged as a whole, not one column at a time."""
    output = str(Mermaid(metaclass=composite_foreign_key_metadata, column_sort="key-based"))

    assert "accounts ||--o| profiles : tenant_id" in output
    assert "accounts |o--o{ invoices : tenant_id" in output
    assert "accounts |o--o{ invoices : account_id" in output


def test_mermaid_part_of_a_composite_primary_key_is_not_unique():
    """A link table's foreign keys each point many rows at one parent."""
    metadata = MetaData()
    Table("users", metadata, Column("id", sqlalchemy.Uuid, primary_key=True))
    Table("groups", metadata, Column("id", sqlalchemy.Uuid, primary_key=True))
    Table(
        "memberships",
        metadata,
        Column("user_id", sqlalchemy.Uuid, sqlalchemy.ForeignKey("users.id"), primary_key=True),
        Column("group_id", sqlalchemy.Uuid, sqlalchemy.ForeignKey("groups.id"), primary_key=True),
    )

    output = str(Mermaid(metaclass=metadata, column_sort="key-based"))

    assert "users ||--o{ memberships : user_id" in output
    assert "groups ||--o{ memberships : group_id" in output


def test_mermaid_escapes_double_quotes():
    metadata = MetaData()
    table = Table(
        "monitors",
        metadata,
        Column("size", Enum('24"', '27"', name="size_enum"), nullable=False, comment='The "visible" size'),
        Column("name", sqlalchemy.String(5, collation="de_DE"), nullable=False),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based", max_enum_members=3)

    assert mermaid._column(table.columns["size"]) == (
        '    ENUM size "The #quot;visible#quot; size; values: 24#quot;, 27#quot;"\n'
    )
    name_column = mermaid._column(table.columns["name"])
    assert name_column.endswith("-COLLATE-de_DE name\n")
    assert '"' not in name_column


def test_mermaid_escapes_line_breaks_and_literal_entity_codes():
    metadata = MetaData()
    table = Table(
        "monitors",
        metadata,
        Column(
            "label",
            Enum('24"', 'say "#quot;"', name="label_enum"),
            nullable=False,
            comment='Line one\nLine two with literal #quot; and "quote"',
        ),
    )
    mermaid = Mermaid(metaclass=metadata, column_sort="key-based", max_enum_members=3)

    assert mermaid._column(table.columns["label"]) == (
        '    ENUM label "Line one<br/>Line two with literal #35;quot; and #quot;quote#quot;; '
        'values: 24#quot;, say #quot;#35;quot;#quot;"\n'
    )
