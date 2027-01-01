from pathlib import Path
from typing import Literal

import pytest
from typer.testing import CliRunner

from paracelsus.cli import app

from .utils import mermaid_assert

runner = CliRunner()


def test_graph(package_path: Path):
    result = runner.invoke(
        app,
        ["graph", "example.base:Base", "--import-module", "example.models", "--python-dir", str(package_path)],
    )

    assert result.exit_code == 0
    mermaid_assert(result.stdout)


def test_graph_wildcard_import(package_path: Path):
    result = runner.invoke(
        app,
        ["graph", "example.base:Base", "--import-module", "example.models:*", "--python-dir", str(package_path)],
    )

    assert result.exit_code == 0
    mermaid_assert(result.stdout)


def test_graph_from_metadata(package_path: Path):
    result = runner.invoke(
        app,
        ["graph", "example.core:metadata", "--python-dir", str(package_path)],
    )

    assert result.exit_code == 0, result.output
    mermaid_assert(result.stdout)


def test_graph_glob_import(package_path: Path):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "globpkg.*.models:*",
            "--python-dir",
            str(package_path),
        ],
    )

    assert result.exit_code == 0, result.output
    assert "glob_alpha {" in result.stdout
    assert "glob_beta {" in result.stdout
    assert "glob_root {" not in result.stdout


def test_graph_recursive_glob_import(package_path: Path):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "globpkg.**.models:*",
            "--python-dir",
            str(package_path),
        ],
    )

    assert result.exit_code == 0, result.output
    assert "glob_alpha {" in result.stdout
    assert "glob_beta {" in result.stdout
    assert "glob_root {" in result.stdout


def test_graph_dbml_format(package_path: Path):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--format",
            "dbml",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Table users {" in result.stdout
    assert "Ref: posts.author > users.id" in result.stdout
    assert result.stdout.endswith("\n")
    assert not result.stdout.endswith("\n\n")


def test_inject_dbml_format(package_path: Path):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--format",
            "dbml",
        ],
    )

    assert result.exit_code == 0, result.output
    content = (package_path / "README.md").read_text()
    assert "```dbml" in content
    assert "Table users {" in content


def test_graph_without_pyproject(package_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        ["graph", "example.base:Base", "--import-module", "example.models", "--python-dir", str(package_path)],
    )

    assert result.exit_code == 0, result.output
    mermaid_assert(result.stdout)


def test_inject_without_pyproject(package_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
        ],
    )

    assert result.exit_code == 0, result.output
    with open(package_path / "README.md") as fp:
        mermaid_assert(fp.read())


def test_graph_explicit_missing_config_fails(package_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--config",
            str(tmp_path / "missing.toml"),
            "--python-dir",
            str(package_path),
        ],
    )

    assert result.exit_code != 0
    assert "does not exist" in result.output


@pytest.mark.parametrize("column_sort_arg", ["key-based", "preserve-order"])
def test_graph_column_sort(package_path: Path, column_sort_arg: Literal["key-based", "preserve-order"]):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--column-sort",
            column_sort_arg,
        ],
    )

    assert result.exit_code == 0
    mermaid_assert(result.stdout)


def test_graph_with_exclusion(package_path: Path):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--exclude-tables",
            "comments",
        ],
    )
    assert result.exit_code == 0
    assert "posts {" in result.stdout
    assert "comments {" not in result.stdout


def test_graph_with_inclusion(package_path: Path):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--include-tables",
            "comments",
        ],
    )
    assert result.exit_code == 0
    assert "posts {" not in result.stdout
    assert "comments {" in result.stdout


def test_inject_check(package_path: Path):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--check",
        ],
    )
    assert result.exit_code == 1


def test_inject(package_path: Path):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
        ],
    )
    assert result.exit_code == 0

    with open(package_path / "README.md") as fp:
        readme = fp.read()
        mermaid_assert(readme)


@pytest.mark.parametrize("column_sort_arg", ["key-based", "preserve-order"])
def test_inject_column_sort(package_path: Path, column_sort_arg: Literal["key-based", "preserve-order"]):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--column-sort",
            column_sort_arg,
        ],
    )
    assert result.exit_code == 0

    with open(package_path / "README.md") as fp:
        readme = fp.read()
        mermaid_assert(readme)


def test_inject_pyproject_configuration(package_path: Path):
    """Test that the pyproject.toml configuration is used when base class path is not passed as argument."""
    result = runner.invoke(
        app,
        ["inject", str(package_path / "README.md")],
    )
    assert result.exit_code == 0

    with open(package_path / "README.md") as fp:
        readme = fp.read()
        mermaid_assert(readme)


def test_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0


def test_graph_with_inclusion_regex(package_path: Path):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--include-tables",
            "^com.*",
        ],
    )
    assert result.exit_code == 0
    assert "comments {" in result.stdout
    assert "users {" not in result.stdout
    assert "post{" not in result.stdout


def test_graph_with_exclusion_regex(package_path: Path):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--exclude-tables",
            "^pos*.",
        ],
    )
    assert result.exit_code == 0
    assert "comments {" in result.stdout
    assert "users {" in result.stdout
    assert "post {" not in result.stdout


@pytest.mark.parametrize("layout_arg", ["dagre", "elk"])
def test_graph_layout(package_path: Path, layout_arg: Literal["dagre", "elk"]):
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--layout",
            layout_arg,
        ],
    )

    assert result.exit_code == 0
    mermaid_assert(result.stdout)


@pytest.mark.parametrize("layout_arg", ["dagre", "elk"])
def test_inject_layout(package_path: Path, layout_arg: Literal["dagre", "elk"]):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--layout",
            layout_arg,
        ],
    )
    assert result.exit_code == 0

    with open(package_path / "README.md") as fp:
        readme = fp.read()
        mermaid_assert(readme)


def test_inject_layout_with_custom_smaller_config(package_path: Path, expected_mermaid_smaller_graph: str):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--layout",
            "dagre",
            "--config",
            str(package_path / "smaller_graph.config.toml"),
        ],
    )
    assert result.exit_code == 0, result.output

    generated_readme = (package_path / "README.md").read_text()

    assert generated_readme == expected_mermaid_smaller_graph


def test_inject_layout_with_custom_complete_config(package_path: Path, expected_mermaid_complete_graph: str):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--layout",
            "dagre",
            "--config",
            str(package_path / "complete_graph.config.toml"),
        ],
    )
    assert result.exit_code == 0, result.output

    generated_readme = (package_path / "README.md").read_text()

    assert generated_readme == expected_mermaid_complete_graph


def test_inject_cardinalities_mermaid(package_path: Path, expected_mermaid_cardinalities_graph: str):
    result = runner.invoke(
        app,
        [
            "inject",
            str(package_path / "README.md"),
            "--python-dir",
            str(package_path),
            "--config",
            str(package_path / "cardinalities.config.toml"),
        ],
    )

    assert result.exit_code == 0, result.output

    generated_readme = (package_path / "README.md").read_text()

    assert generated_readme == expected_mermaid_cardinalities_graph


def test_graph_with_custom_type_delimiter(package_path: Path):
    """Test that custom type parameter delimiter works via CLI."""
    result = runner.invoke(
        app,
        [
            "graph",
            "example.base:Base",
            "--import-module",
            "example.models",
            "--python-dir",
            str(package_path),
            "--type-parameter-delimiter",
            "_",
        ],
    )

    assert result.exit_code == 0, result.output
    # The output should be valid mermaid
    mermaid_assert(result.stdout)


@pytest.mark.parametrize(
    "config_line, cli_args, expected",
    [
        ("", [], 'ENUM status "values: draft, review, ..., archived"\n'),
        ("", ["--max-enum-members", "10"], 'ENUM status "values: draft, review, published, archived"\n'),
        ("", ["--max-enum-members", "0"], "ENUM status\n"),
        ("max_enum_members = 10", [], 'ENUM status "values: draft, review, published, archived"\n'),
        ("max_enum_members = 10", ["--max-enum-members", "0"], "ENUM status\n"),
    ],
)
def test_graph_max_enum_members(package_path: Path, config_line: str, cli_args: list[str], expected: str):
    """The limit reaches the diagram from the default, the option, and pyproject.toml."""
    (package_path / "pyproject.toml").write_text(f'[tool.paracelsus]\nbase = "example.enums:metadata"\n{config_line}\n')

    result = runner.invoke(app, ["graph", "--python-dir", str(package_path), *cli_args])

    assert result.exit_code == 0, result.output
    assert expected in result.stdout


def test_inject_max_enum_members(package_path: Path):
    """The limit reaches diagrams injected into markdown files."""
    readme = package_path / "README.md"
    readme.write_text("<!-- BEGIN_SQLALCHEMY_DOCS -->\n<!-- END_SQLALCHEMY_DOCS -->\n")

    result = runner.invoke(
        app,
        [
            "inject",
            str(readme),
            "example.enums:metadata",
            "--python-dir",
            str(package_path),
            "--max-enum-members",
            "10",
        ],
    )

    assert result.exit_code == 0, result.output
    assert 'ENUM status "values: draft, review, published, archived"' in readme.read_text()
