import textwrap

import pytest
from sqlalchemy import Column, ForeignKeyConstraint, MetaData, Table, UniqueConstraint, Uuid


@pytest.fixture()
def mermaid_full_string_with_no_layout(mermaid_full_string_preseve_column_sort: str) -> str:
    return mermaid_full_string_preseve_column_sort


@pytest.fixture()
def mermaid_full_string_with_dagre_layout(mermaid_full_string_preseve_column_sort: str) -> str:
    front_matter = textwrap.dedent(
        """
        ---
            config:
                layout: dagre
        ---
        """
    )
    return f"{front_matter}{mermaid_full_string_preseve_column_sort}"


@pytest.fixture()
def mermaid_full_string_with_elk_layout(mermaid_full_string_preseve_column_sort: str) -> str:
    front_matter = textwrap.dedent(
        """
        ---
            config:
                layout: elk
        ---
        """
    )
    return f"{front_matter}{mermaid_full_string_preseve_column_sort}"


@pytest.fixture
def composite_foreign_key_metadata() -> MetaData:
    """Tables whose foreign key to ``accounts`` pairs its id with the tenant that owns it."""
    metadata = MetaData()
    Table(
        "accounts",
        metadata,
        Column("id", Uuid, primary_key=True),
        Column("tenant_id", Uuid, nullable=False),
        UniqueConstraint("id", "tenant_id"),
    )
    Table(
        "profiles",
        metadata,
        Column("id", Uuid, primary_key=True),
        Column("tenant_id", Uuid, nullable=False),
        ForeignKeyConstraint(["id", "tenant_id"], ["accounts.id", "accounts.tenant_id"]),
    )
    Table(
        "invoices",
        metadata,
        Column("id", Uuid, primary_key=True),
        Column("account_id", Uuid, nullable=True),
        Column("tenant_id", Uuid, nullable=False),
        ForeignKeyConstraint(["account_id", "tenant_id"], ["accounts.id", "accounts.tenant_id"]),
    )
    return metadata
