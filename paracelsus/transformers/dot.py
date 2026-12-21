import logging
from typing import ClassVar

from sqlalchemy.exc import NoReferencedColumnError, NoReferencedTableError
from sqlalchemy.sql.schema import MetaData, Table

from paracelsus.compat.pydot_compat import Dot as PydotDot
from paracelsus.compat.pydot_compat import Edge, Node
from paracelsus.config import Layouts

from .utils import is_unique, sort_columns

logger = logging.getLogger(__name__)


def _dot_arrow(*, nullable: bool, many: bool) -> str:
    if many:
        return "crowodot" if nullable else "crowtee"
    return "teeodot" if nullable else "teetee"


class Dot:
    comment_format: ClassVar[str] = "dot"

    def __init__(
        self,
        metaclass: MetaData,
        column_sort: str,
        omit_comments: bool = False,
        layout: Layouts | None = None,
    ) -> None:
        self.metadata: MetaData = metaclass
        self.graph: PydotDot = PydotDot("database", graph_type="graph")
        self.column_sort: str = column_sort
        self.omit_comments: bool = omit_comments
        self.layout: Layouts | None = layout

        for table in self.metadata.tables.values():
            node = Node(name=table.name)
            node.set("label", self._table_label(table))
            node.set("shape", "none")
            node.set("margin", "0")
            self.graph.add_node(node)
            for column in table.columns:
                for foreign_key in column.foreign_keys:
                    try:
                        l_column = foreign_key.column
                    except (NoReferencedColumnError, NoReferencedTableError):
                        target_table = foreign_key.target_fullname.rsplit(".", 1)[0]
                        logger.warning(
                            f"Table '{table.fullname}.{column.name}' is a foreign key to '{target_table}' "
                            "which is not included in the graph, skipping the connection."
                        )
                        continue

                    left_table = l_column.table

                    # We don't add the connection to the fk table if the latter
                    # is not included in our graph.
                    if left_table.key not in self.metadata.tables:
                        logger.warning(
                            f"Table '{table.fullname}.{column.name}' is a foreign key to '{left_table.fullname}' "
                            "which is not included in the graph, skipping the connection."
                        )
                        continue

                    edge = Edge(left_table.name, table.name)
                    edge.set("label", column.name)
                    edge.set("dir", "both")
                    edge.set(
                        "arrowhead",
                        _dot_arrow(nullable=bool(column.nullable), many=not is_unique(column)),
                    )
                    edge.set(
                        "arrowtail",
                        _dot_arrow(nullable=bool(column.nullable), many=not is_unique(l_column)),
                    )

                    self.graph.add_edge(edge)

    def _table_label(self, table: Table) -> str:
        column_output = ""
        columns = sort_columns(table_columns=table.columns, column_sort=self.column_sort)
        for column in columns:
            attributes = set()
            if column.primary_key:
                attributes.add("Primary Key")

            if len(column.foreign_keys) > 0:
                attributes.add("Foreign Key")

            if is_unique(column) and not column.primary_key:
                attributes.add("Unique")

            column_output += f'        <tr><td align="left">{column.type}</td><td align="left">{column.name}</td><td>{", ".join(sorted(attributes))}</td></tr>\n'

        return f"""<
    <table border="0" cellborder="1" cellspacing="0" cellpadding="4">
        <tr><td colspan="3" bgcolor="lightblue"><b>{table.name}</b></td></tr>
{column_output.rstrip()}
    </table>
>"""

    def __str__(self) -> str:
        return self.graph.to_string()
