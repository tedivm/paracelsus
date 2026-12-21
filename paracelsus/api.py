import re
from dataclasses import asdict
from pathlib import Path
from textwrap import dedent

from paracelsus.config import (
    ColumnSorts,
    Formats,
    Layouts,
    ParacelsusSettingsForGraph,
)
from paracelsus.graph import get_graph_string, transformers
from paracelsus.pyproject import get_pyproject_settings


def get_base_class(base_class_path: str | None, base_from_config: str) -> str:
    if base_class_path:
        return base_class_path
    if base_from_config:
        return base_from_config

    raise ValueError(
        dedent(
            """\
        Either provide the base_class_path argument or define `base` in the pyproject.toml file:
            [tool.paracelsus]
            base = "example.base:Base"
        """
        )
    )


def build_graph_settings(
    base_class_path: str | None = None,
    *,
    config: Path | None = None,
    import_module: list[str] | None = None,
    exclude_tables: list[str] | None = None,
    include_tables: list[str] | None = None,
    python_dir: list[Path] | None = None,
    format: Formats | str = Formats.mermaid,
    column_sort: ColumnSorts | str | None = None,
    omit_comments: bool | None = None,
    max_enum_members: int | None = None,
    layout: Layouts | str | None = None,
    type_parameter_delimiter: str | None = None,
) -> ParacelsusSettingsForGraph:
    """Resolve explicit arguments and pyproject.toml configuration into graph settings."""
    config_path = config if config is not None else Path.cwd() / "pyproject.toml"
    settings = get_pyproject_settings(config_file=config_path)

    format_value = format if isinstance(format, Formats) else Formats(format)
    column_sort_value = (
        column_sort if column_sort is None or isinstance(column_sort, ColumnSorts) else ColumnSorts(column_sort)
    )
    layout_value = layout if layout is None or isinstance(layout, Layouts) else Layouts(layout)

    return ParacelsusSettingsForGraph(
        base_class_path=get_base_class(base_class_path, settings.base),
        import_module=(import_module or []) + settings.imports,
        include_tables=set((include_tables or []) + settings.include_tables),
        exclude_tables=set((exclude_tables or []) + settings.exclude_tables),
        python_dir=[Path(p) for p in (python_dir or [])],
        format=format_value,
        column_sort=column_sort_value if column_sort_value is not None else settings.column_sort,
        omit_comments=omit_comments if omit_comments is not None else settings.omit_comments,
        max_enum_members=max_enum_members if max_enum_members is not None else settings.max_enum_members,
        layout=layout_value,
        type_parameter_delimiter=type_parameter_delimiter
        if type_parameter_delimiter is not None
        else settings.type_parameter_delimiter,
    )


def graph(
    base_class_path: str | None = None,
    *,
    config: Path | None = None,
    import_module: list[str] | None = None,
    exclude_tables: list[str] | None = None,
    include_tables: list[str] | None = None,
    python_dir: list[Path] | None = None,
    format: Formats | str = Formats.mermaid,
    column_sort: ColumnSorts | str | None = None,
    omit_comments: bool | None = None,
    max_enum_members: int | None = None,
    layout: Layouts | str | None = None,
    type_parameter_delimiter: str | None = None,
) -> str:
    """Generate a graph string programmatically without going through Typer.

    Arguments have the same meaning as their CLI counterparts. ``config`` defaults
    to ``./pyproject.toml`` when present.
    """
    settings = build_graph_settings(
        base_class_path,
        config=config,
        import_module=import_module,
        exclude_tables=exclude_tables,
        include_tables=include_tables,
        python_dir=python_dir,
        format=format,
        column_sort=column_sort,
        omit_comments=omit_comments,
        max_enum_members=max_enum_members,
        layout=layout,
        type_parameter_delimiter=type_parameter_delimiter,
    )
    return get_graph_string(**asdict(settings))


def _prepare_injection(
    file: Path,
    base_class_path: str | None = None,
    *,
    config: Path | None = None,
    replace_begin_tag: str = "<!-- BEGIN_SQLALCHEMY_DOCS -->",
    replace_end_tag: str = "<!-- END_SQLALCHEMY_DOCS -->",
    import_module: list[str] | None = None,
    exclude_tables: list[str] | None = None,
    include_tables: list[str] | None = None,
    python_dir: list[Path] | None = None,
    format: Formats | str = Formats.mermaid,
    column_sort: ColumnSorts | str | None = None,
    omit_comments: bool | None = None,
    max_enum_members: int | None = None,
    layout: Layouts | str | None = None,
    type_parameter_delimiter: str | None = None,
) -> tuple[str, str]:
    """Generate new markdown content and return ``(old_content, new_content)``."""
    graph_settings = build_graph_settings(
        base_class_path,
        config=config,
        import_module=import_module,
        exclude_tables=exclude_tables,
        include_tables=include_tables,
        python_dir=python_dir,
        format=format,
        column_sort=column_sort,
        omit_comments=omit_comments,
        max_enum_members=max_enum_members,
        layout=layout,
        type_parameter_delimiter=type_parameter_delimiter,
    )
    graph_string = get_graph_string(**asdict(graph_settings))
    comment_format = transformers[graph_settings.format].comment_format

    graph_piece = f"""{replace_begin_tag}
```{comment_format}
{graph_string}
```
{replace_end_tag}"""

    old_content = file.read_text()
    pattern = re.escape(replace_begin_tag) + "(.*)" + re.escape(replace_end_tag)
    new_content = re.sub(pattern, lambda _: graph_piece, old_content, flags=re.MULTILINE | re.DOTALL)
    return old_content, new_content


def inject(
    file: Path,
    base_class_path: str | None = None,
    *,
    config: Path | None = None,
    replace_begin_tag: str = "<!-- BEGIN_SQLALCHEMY_DOCS -->",
    replace_end_tag: str = "<!-- END_SQLALCHEMY_DOCS -->",
    import_module: list[str] | None = None,
    exclude_tables: list[str] | None = None,
    include_tables: list[str] | None = None,
    python_dir: list[Path] | None = None,
    format: Formats | str = Formats.mermaid,
    check: bool = False,
    column_sort: ColumnSorts | str | None = None,
    omit_comments: bool | None = None,
    max_enum_members: int | None = None,
    layout: Layouts | str | None = None,
    type_parameter_delimiter: str | None = None,
) -> bool:
    """Inject a generated graph into a markdown file without going through Typer.

    Returns ``True`` when the generated content differs from the existing file.
    When ``check`` is true, the file is not modified.
    """
    file = Path(file)
    old_content, new_content = _prepare_injection(
        file,
        base_class_path,
        config=config,
        replace_begin_tag=replace_begin_tag,
        replace_end_tag=replace_end_tag,
        import_module=import_module,
        exclude_tables=exclude_tables,
        include_tables=include_tables,
        python_dir=python_dir,
        format=format,
        column_sort=column_sort,
        omit_comments=omit_comments,
        max_enum_members=max_enum_members,
        layout=layout,
        type_parameter_delimiter=type_parameter_delimiter,
    )
    changed = old_content != new_content
    if changed and not check:
        file.write_text(new_content)
    return changed
