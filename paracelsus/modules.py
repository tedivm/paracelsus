from collections.abc import Iterable
from pathlib import Path

GLOB_CHARACTERS = ("*", "?", "[")


def has_glob_pattern(pattern: str) -> bool:
    """Return whether a module pattern contains shell-style glob characters."""
    return any(char in pattern for char in GLOB_CHARACTERS)


def expand_module_pattern(pattern: str, search_paths: Iterable[Path]) -> list[str]:
    """Expand a dotted module glob pattern into sorted importable module names.

    Supported wildcards are standard shell-style patterns (``*``, ``?``, ``[...]``)
    as well as recursive ``**`` path segments.
    """
    if not pattern or "/" in pattern or "\\" in pattern:
        raise ValueError(f"Invalid module pattern: {pattern!r}")

    segments = pattern.split(".")
    if any(not segment for segment in segments):
        raise ValueError(f"Invalid module pattern: {pattern!r}")

    relative_patterns = (
        "/".join(segments) + ".py",
        "/".join(segments) + "/__init__.py",
    )
    modules: set[str] = set()
    seen_roots: set[Path] = set()

    for search_path in search_paths:
        root = Path(search_path).resolve()
        if root in seen_roots or not root.is_dir():
            continue
        seen_roots.add(root)

        for relative_pattern in relative_patterns:
            for candidate in root.glob(relative_pattern):
                if not candidate.is_file():
                    continue
                try:
                    relative = candidate.relative_to(root)
                except ValueError:
                    continue

                parts = list(relative.parts)
                if parts[-1] == "__init__.py":
                    parts = parts[:-1]
                else:
                    parts[-1] = parts[-1][:-3]

                if not parts:
                    continue
                if any(part == "__pycache__" or part.startswith(".") or not part.isidentifier() for part in parts):
                    continue
                modules.add(".".join(parts))

    if not modules:
        raise ModuleNotFoundError(f"No modules found matching pattern: {pattern}")
    return sorted(modules)
