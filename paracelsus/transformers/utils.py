from sqlalchemy.sql import ColumnCollection
from sqlalchemy.sql.schema import Column, ForeignKey, UniqueConstraint


def key_based_column_sort(column: Column) -> str:
    if column.primary_key:
        prefix = "01"
    elif len(column.foreign_keys):
        prefix = "02"
    else:
        prefix = "03"
    return f"{prefix}_{column.name}"


def sort_columns(table_columns: ColumnCollection, column_sort: str) -> list:
    match column_sort:
        case "preserve-order":
            columns = [column for column in table_columns]
        case _:
            columns = sorted(table_columns, key=key_based_column_sort)

    return columns


def is_unique(column: Column) -> bool:
    """Determine if a column is unique.

    A single column is considered unique in any of the following cases:

    - It has the ``unique`` attribute set to ``True``.
    - It is a primary key.
    - There is a ``UniqueConstraint`` defined on the table that includes **only** this column.
    """
    if column.unique or column.primary_key:
        return True

    # It's unique if there's a UniqueConstraint on just this column.
    for constraint in column.table.constraints:
        if isinstance(constraint, UniqueConstraint) and constraint.columns.keys() == [column.key]:
            return True

    return False


def _identifies_one_row(columns: list[Column]) -> bool:
    """Whether a value for these columns of one table matches at most one row, because they contain a whole key."""
    names = {column.key for column in columns}
    table = columns[0].table
    keys = [set(table.primary_key.columns.keys())]
    keys += [set(c.columns.keys()) for c in table.constraints if isinstance(c, UniqueConstraint)]
    keys += [{column.key} for column in columns if column.unique]
    return any(key and key <= names for key in keys)


def relationship(foreign_key: ForeignKey) -> tuple[bool, bool, bool]:
    """Return ``(parent_optional, parent_many, child_many)`` for the relationship a foreign key draws.

    A composite foreign key is judged as a whole. The child side has no minimum to return: a foreign key never
    requires a parent to have children, so it always starts at zero.
    """
    constraint = foreign_key.constraint
    elements = list(constraint.elements) if constraint is not None else [foreign_key]
    children = [element.parent for element in elements]
    parents = [element.column for element in elements]
    return (
        any(child.nullable for child in children),
        not _identifies_one_row(parents),
        not _identifies_one_row(children),
    )
