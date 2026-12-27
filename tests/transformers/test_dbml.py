from paracelsus.transformers.dbml import DBML

from ..utils import trailing_newline_assert


def test_dbml_basic(metaclass):
    output = str(DBML(metaclass=metaclass, column_sort="key-based"))

    assert "Table users {" in output
    assert "Table posts {" in output
    assert "Table comments {" in output
    assert "id CHAR(32) [pk]" in output
    assert "created DATETIME [not null]" in output
    assert "display_name VARCHAR(100)" in output
    assert "live BOOLEAN [note: 'True if post is published']" in output
    assert "Ref: comments.author > users.id" in output
    assert "Ref: comments.post > posts.id" in output
    assert "Ref: posts.author > users.id" in output
    trailing_newline_assert(output)


def test_dbml_omit_comments(metaclass):
    output = str(DBML(metaclass=metaclass, column_sort="key-based", omit_comments=True))
    assert "True if post is published" not in output


def test_dbml_enum_definition():
    from sqlalchemy import Column, Enum, Integer, MetaData, Table

    metadata = MetaData()
    Table(
        "jobs",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("status", Enum("draft", "published", "archived", name="job_status"), nullable=False),
    )

    output = str(DBML(metaclass=metadata, column_sort="key-based"))

    assert "Enum job_status {" in output
    assert "  draft\n  published\n  archived\n}" in output
    assert "status job_status [not null]" in output


def test_dbml_escapes_notes_and_multi_word_types():
    from sqlalchemy import Column, Integer, MetaData, Table
    from sqlalchemy.types import DOUBLE_PRECISION

    metadata = MetaData()
    Table(
        "measurements",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("value", DOUBLE_PRECISION(), nullable=False, comment="Owner's value"),
    )

    output = str(DBML(metaclass=metadata, column_sort="key-based"))

    assert "value \"DOUBLE PRECISION\" [not null, note: 'Owner\\'s value']" in output


def test_dbml_one_to_one_and_schema():
    from sqlalchemy import Column, ForeignKey, Integer, MetaData, Table

    metadata = MetaData(schema="analytics")
    Table("users", metadata, Column("id", Integer, primary_key=True))
    Table(
        "profiles",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("user_id", Integer, ForeignKey("users.id"), nullable=True, unique=True),
    )

    output = str(DBML(metaclass=metadata, column_sort="key-based"))

    assert "Table analytics.users {" in output
    assert "Table analytics.profiles {" in output
    assert "user_id INTEGER [unique]" in output
    assert "Ref: analytics.users.id - analytics.profiles.user_id" in output


def test_dbml_composite_primary_key_link_table():
    from sqlalchemy import Column, ForeignKey, Integer, MetaData, Table

    metadata = MetaData()
    Table("users", metadata, Column("id", Integer, primary_key=True))
    Table("groups", metadata, Column("id", Integer, primary_key=True))
    Table(
        "memberships",
        metadata,
        Column("user_id", Integer, ForeignKey("users.id"), primary_key=True),
        Column("group_id", Integer, ForeignKey("groups.id"), primary_key=True),
    )

    output = str(DBML(metaclass=metadata, column_sort="key-based"))

    assert "Ref: memberships.user_id > users.id" in output
    assert "Ref: memberships.group_id > groups.id" in output
    assert "Ref: groups.id - memberships.group_id" not in output
    assert "Ref: users.id - memberships.user_id" not in output
