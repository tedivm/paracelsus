import logging
import re
import textwrap

import sqlalchemy
from sqlalchemy.exc import NoReferencedColumnError, NoReferencedTableError
from sqlalchemy.sql.schema import Column, MetaData, Table

from paracelsus.config import MAX_ENUM_MEMBERS_DEFAULT, Layouts

from .utils import is_unique, relationship, sort_columns

logger = logging.getLogger(__name__)


def sanitize_type_for_mermaid(type_str: str, delimiter: str = "-") -> str:
    """Sanitize type strings for Mermaid by replacing commas and whitespace and removing quotes.

    Args:
        type_str: The type string to sanitize (e.g., "NUMERIC(10, 2)" or "DOUBLE PRECISION")
        delimiter: The delimiter to use instead of commas and spaces (default: "-")

    Returns:
        Sanitized type string (e.g., "NUMERIC(10-2)" or "DOUBLE-PRECISION")

    Raises:
        ValueError: If delimiter contains comma or space characters

    Note:
        Mermaid ER diagrams use commas and whitespace as structural separators, so these
        characters in type strings break the parser. Double quotes, such as those around
        a collation name, also end the type. This function removes double quotes and
        replaces commas (including surrounding whitespace) and remaining whitespace with
        a safe delimiter. See GitHub issues #51 and #64.
    """
    if "," in delimiter or " " in delimiter:
        raise ValueError(f"Type parameter delimiter cannot contain commas or spaces, got: {delimiter!r}")

    # Collations are quoted, as in VARCHAR COLLATE "de_DE", and a quote would end the type.
    sanitized = re.sub(r"\s*,\s*", delimiter, str(type_str).replace('"', ""))
    return re.sub(r"\s+", delimiter, sanitized)


_ENTITY_RE = re.compile(r"#[A-Za-z0-9]+;")


def _escape_mermaid_text(value: str) -> str:
    """Escape text placed inside a quoted Mermaid ER attribute comment.

    Mermaid has no backslash escape inside quoted attribute text. Double quotes end
    the text, raw line breaks split the statement, and ``#name;`` or ``#123;``
    sequences are decoded as entity codes. Escape existing entity openers before
    adding our own so literal text round-trips.
    """
    value = value.replace("\r\n", "<br/>").replace("\r", "<br/>").replace("\n", "<br/>")
    value = _ENTITY_RE.sub(lambda match: "#35;" + match.group(0)[1:], value)
    return value.replace('"', "#quot;")


def _mermaid_left_cardinality(*, optional: bool, many: bool) -> str:
    if many:
        return "}o" if optional else "}|"
    return "|o" if optional else "||"


def _mermaid_right_cardinality(*, many: bool) -> str:
    return "o{" if many else "o|"


class Mermaid:
    comment_format: str = "mermaid"
    metadata: MetaData
    column_sort: str
    omit_comments: bool
    max_enum_members: int
    layout: Layouts | None
    type_parameter_delimiter: str

    def __init__(
        self,
        metaclass: MetaData,
        column_sort: str,
        omit_comments: bool = False,
        max_enum_members: int = MAX_ENUM_MEMBERS_DEFAULT,
        layout: Layouts | None = None,
        type_parameter_delimiter: str = "-",
    ) -> None:
        self.metadata = metaclass
        self.column_sort = column_sort
        self.omit_comments = omit_comments
        self.max_enum_members = max_enum_members
        self.layout: Layouts | None = layout

        # Validate delimiter doesn't contain commas or spaces
        if "," in type_parameter_delimiter or " " in type_parameter_delimiter:
            raise ValueError(
                f"Type parameter delimiter cannot contain commas or spaces, got: {type_parameter_delimiter!r}"
            )
        self.type_parameter_delimiter = type_parameter_delimiter

    def _table(self, table: Table) -> str:
        output = f"  {table.name}"
        output += " {\n"
        columns = sort_columns(table_columns=table.columns, column_sort=self.column_sort)
        for column in columns:
            output += self._column(column)
        output += "  }\n\n"
        return output

    def _column(self, column: Column) -> str:
        options = []
        col_type = column.type
        is_enum = isinstance(col_type, sqlalchemy.Enum)

        # Sanitize type string to replace commas with delimiter (GitHub issue #51)
        sanitized_type = sanitize_type_for_mermaid(str(col_type), self.type_parameter_delimiter)
        column_str = f"ENUM {column.name}" if is_enum else f"{sanitized_type} {column.name}"

        if column.primary_key:
            if len(column.foreign_keys) > 0:
                column_str += " PK,FK"
            else:
                column_str += " PK"
        elif len(column.foreign_keys) > 0:
            column_str += " FK"
        elif is_unique(column):
            column_str += " UK"

        if column.comment and not self.omit_comments:
            options.append(column.comment)

        if column.nullable:
            options.append("nullable")

        if column.index:
            options.append("indexed")

        # For ENUM, add values as a separate part
        option_str = ",".join(options)

        if is_enum and self.max_enum_members > 0:
            enum_list = list(col_type.enums)  # type: ignore # MyPy will fail here, but this code works.
            if len(enum_list) <= self.max_enum_members:
                enum_values = ", ".join(enum_list)
            else:
                displayed_values = enum_list[: self.max_enum_members - 1]
                enum_values = ", ".join([*displayed_values, "...", enum_list[-1]])

            if option_str:
                option_str += f"; values: {enum_values}"
            else:
                option_str = f"values: {enum_values}"

        if option_str:
            column_str += f' "{_escape_mermaid_text(option_str)}"'

        return f"    {column_str}\n"

    def _relationships(self, column: Column) -> str:
        output = ""

        column_name = column.name
        right_table = column.table.name

        for foreign_key in column.foreign_keys:
            try:
                lcolumn = foreign_key.column
            except (NoReferencedColumnError, NoReferencedTableError):
                target_table = foreign_key.target_fullname.rsplit(".", 1)[0]
                logger.warning(
                    f"Table '{column.table.fullname}.{column_name}' is a foreign key to '{target_table}' "
                    "which is not included in the graph, skipping the connection."
                )
                continue

            left_table = lcolumn.table

            # We don't add the connection to the fk table if the latter
            # is not included in our graph.
            if left_table.key not in self.metadata.tables:
                logger.warning(
                    f"Table '{column.table.fullname}.{column_name}' is a foreign key to '{left_table.fullname}' "
                    "which is not included in the graph, skipping the connection."
                )
                continue

            parent_optional, parent_many, child_many = relationship(foreign_key)
            left_operand = _mermaid_left_cardinality(optional=parent_optional, many=parent_many)
            right_operand = _mermaid_right_cardinality(many=child_many)
            output += f"  {left_table.name} {left_operand}--{right_operand} {right_table} : {column_name}\n"
        return output

    def __str__(self) -> str:
        output = ""
        if self.layout:
            yaml_front_matter = textwrap.dedent(f"""
            ---
                config:
                    layout: {self.layout.value}
            ---
            """)
            output = yaml_front_matter + output
        output += "erDiagram\n"
        for table in sorted(self.metadata.tables.values(), key=lambda t: t.name):
            output += self._table(table)

        for table in sorted(self.metadata.tables.values(), key=lambda t: t.name):
            for column in table.columns.values():
                if len(column.foreign_keys) > 0:
                    output += self._relationships(column)

        return output
