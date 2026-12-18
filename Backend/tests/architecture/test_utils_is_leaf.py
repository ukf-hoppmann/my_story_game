from __future__ import annotations

import ast
from pathlib import Path

import pytest

SOURCE_ROOT = Path(__file__).parents[2] / "src" / "story_game"
UTILS_FILES = sorted((SOURCE_ROOT / "utils").rglob("*.py"))
LAYERS = (
    "story_game.domain",
    "story_game.application",
    "story_game.api",
    "story_game.infrastructure",
)


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def test_utils_package_exists() -> None:
    assert UTILS_FILES


@pytest.mark.parametrize("path", UTILS_FILES, ids=lambda path: str(path.relative_to(SOURCE_ROOT)))
def test_utils_do_not_import_layers(path: Path) -> None:
    assert {name for name in _imports(path) if name.startswith(LAYERS)} == set()


@pytest.mark.parametrize(
    "path",
    sorted((SOURCE_ROOT / "application").rglob("*.py")),
    ids=lambda path: str(path.relative_to(SOURCE_ROOT)),
)
def test_application_does_not_import_utils_logging(path: Path) -> None:
    assert {
        name for name in _imports(path) if name.startswith("story_game.utils.logging")
    } == set()
