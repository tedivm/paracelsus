from pathlib import Path

from paracelsus.api import graph, inject

from .utils import mermaid_assert


def test_graph_api_with_cwd_config(package_path: Path):
    output = graph()
    mermaid_assert(output)


def test_inject_api_with_cwd_config(package_path: Path):
    readme = package_path / "README.md"
    assert inject(readme) is True
    mermaid_assert(readme.read_text())


def test_inject_api_check_does_not_write(package_path: Path):
    readme = package_path / "README.md"
    old_content = readme.read_text()

    assert inject(readme, check=True) is True
    assert readme.read_text() == old_content

    assert inject(readme) is True
    assert inject(readme, check=True) is False


def test_graph_api_with_explicit_options(package_path: Path):
    output = graph(
        "example.base:Base",
        import_module=["example.models"],
        python_dir=[package_path],
        format="dbml",
    )
    assert "Table users {" in output
    assert "Ref: posts.author > users.id" in output
