from pathlib import Path

import pytest

from paracelsus.modules import expand_module_pattern, has_glob_pattern


def _write_module(root: Path, module: str) -> None:
    parts = module.split(".")
    package_dir = root.joinpath(*parts[:-1])
    package_dir.mkdir(parents=True, exist_ok=True)
    (package_dir / f"{parts[-1]}.py").write_text("")


def test_has_glob_pattern():
    assert has_glob_pattern("example.*.models")
    assert has_glob_pattern("example.fo?.models")
    assert has_glob_pattern("example.v[12].models")
    assert not has_glob_pattern("example.models")


def test_expand_module_pattern_supports_star_question_and_recursive(tmp_path: Path):
    for module in (
        "pkg.models",
        "pkg.alpha.models",
        "pkg.beta.models",
        "pkg.nested.deep.models",
    ):
        _write_module(tmp_path, module)

    assert expand_module_pattern("pkg.*.models", [tmp_path]) == [
        "pkg.alpha.models",
        "pkg.beta.models",
    ]
    assert expand_module_pattern("pkg.????.models", [tmp_path]) == ["pkg.beta.models"]
    assert expand_module_pattern("pkg.?????.models", [tmp_path]) == ["pkg.alpha.models"]
    assert expand_module_pattern("pkg.**.models", [tmp_path]) == [
        "pkg.alpha.models",
        "pkg.beta.models",
        "pkg.models",
        "pkg.nested.deep.models",
    ]
    assert expand_module_pattern("pkg.[ab]*.models", [tmp_path]) == [
        "pkg.alpha.models",
        "pkg.beta.models",
    ]


def test_expand_module_pattern_raises_when_no_matches(tmp_path: Path):
    with pytest.raises(ModuleNotFoundError, match="No modules found"):
        expand_module_pattern("pkg.*.models", [tmp_path])


@pytest.mark.parametrize("pattern", ["", "pkg..models", "pkg/models", "pkg\\models"])
def test_expand_module_pattern_rejects_invalid_patterns(pattern: str, tmp_path: Path):
    with pytest.raises(ValueError, match="Invalid module pattern"):
        expand_module_pattern(pattern, [tmp_path])
