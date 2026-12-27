import logging
import re
from typing import ClassVar

import sqlalchemy
from sqlalchemy.exc import NoReferencedColumnError, NoReferencedTableError
from sqlalchemy.sql.schema import Column, MetaData, Table

from .utils import identifies_one_row, is_unique, sort_columns

logger = logging.getLogger(__name__)

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _format_identifier(value: str) -> str:
    if _IDENTIFIER_RE.fullmatch(value):
        return value
    escaped = value.replace('"', '\\"')
    return f'"{escaped}"'


def _quote_dbml_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")
    return f"'{escaped}'"


def _format_type(value: str) -> str:
    type_str = re.sub(r",\s+", ",", value.strip())
    if any(char.isspace() for char in type_str):
        escaped = type_str.replace('"', '\\"')
        return f'"{escaped}"'
    return type_str


class DBML:
    comment_format: ClassVar[str] = "dbml"

    def __init__(self, metaclass: MetaData, column_sort: str, omit_comments: bool = False) -> None:
        self.metadata = metaclass
        self.column_sort = column_sort
        self.omit_comments = omit_comments

    def _enum_name(self, table: Table, column: Column, column_type: sqlalchemy.Enum) -> str:
        return column_type.name or f"{table.name}_{column.name}_enum"

    def _table_name(self, table: Table) -> str:
        table_name = _format_identifier(table.name)
        if table.schema:
            return f"{_format_identifier(table.schema)}.{table_name}"
        return table_name

    def _column_name(self, table: Table, column: Column) -> str:
        return f"{self._table_name(table)}.{_format_identifier(column.name)}"

    def _column(self, table: Table, column: Column) -> str:
        column_type = column.type
        if isinstance(column_type, sqlalchemy.Enum):
            type_str = _format_identifier(self._enum_name(table, column, column_type))
        else:
            type_str = _format_type(str(column_type))

        settings = []
        if column.primary_key:
            settings.append("pk")
        elif not column.nullable:
            settings.append("not null")

        if is_unique(column) and not column.primary_key:
            settings.append("unique")

        if column.comment and not self.omit_comments:
            settings.append(f"note: {_quote_dbml_string(column.comment)}")

        column_str = f"{_format_identifier(column.name)} {type_str}"
        if settings:
            column_str += f" [{', '.join(settings)}]"
        return column_str

    def _references(self, table: Table, column: Column) -> list[str]:
        references = []
        for foreign_key in column.foreign_keys:
            try:
                left_column = foreign_key.column
            except (NoReferencedColumnError, NoReferencedTableError):
                target_table = foreign_key.target_fullname.rsplit(".", 1)[0]
                logger.warning(
                    f"Table '{table.fullname}.{column.name}' is a foreign key to '{target_table}' "
                    "which is not included in the graph, skipping the connection."
                )
                continue

            left_table = left_column.table
            if left_table.key not in self.metadata.tables:
                logger.warning(
                    f"Table '{table.fullname}.{column.name}' is a foreign key to '{left_table.fullname}' "
                    "which is not included in the graph, skipping the connection."
                )
                continue

            left_ref = self._column_name(left_table, left_column)
            right_ref = self._column_name(table, column)

            if identifies_one_row([column]):
                references.append(f"Ref: {left_ref} - {right_ref}")
            else:
                references.append(f"Ref: {right_ref} > {left_ref}")

        return references

    def __str__(self) -> str:
        tables = sorted(self.metadata.tables.values(), key=lambda table: (table.schema or "", table.name))
        enums: dict[str, list[str]] = {}

        for table in tables:
            for column in table.columns:
                column_type = column.type
                if isinstance(column_type, sqlalchemy.Enum):
                    enum_name = self._enum_name(table, column, column_type)
                    if enum_name not in enums:
                        enums[enum_name] = list(column_type.enums)

        blocks: list[str] = []
        for enum_name in sorted(enums):
            enum_lines = [f"Enum {_format_identifier(enum_name)} {{"]
            for value in enums[enum_name]:
                enum_lines.append(f"  {_format_identifier(value)}")
            enum_lines.append("}")
            blocks.append("\n".join(enum_lines))

        references: list[str] = []
        for table in tables:
            table_lines = [f"Table {self._table_name(table)} {{"]
            columns = sort_columns(table_columns=table.columns, column_sort=self.column_sort)
            for column in columns:
                table_lines.append(f"  {self._column(table, column)}")
                references.extend(self._references(table, column))
            table_lines.append("}")
            blocks.append("\n".join(table_lines))

        if references:
            blocks.append("\n".join(references))

        if not blocks:
            return ""
        return "\n\n".join(blocks) + "\n"
