"""Imports point inward. Relative imports count like absolute ones."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.helpers.source_tree import imported_modules, is_within, module_name


SOURCE_ROOT = Path(__file__).parents[2] / "src" / "story_game"


def _forbidden(module: str, source: str, packages: tuple[str, ...]) -> set[str]:
    return {name for name in imported_modules(module, source) if is_within(name, packages)}


def _violations(path: Path, packages: tuple[str, ...], do: str) -> list[str]:
    imported = _forbidden(module_name(path), path.read_text(encoding="utf-8"), packages)
    return [
        f"{path.relative_to(SOURCE_ROOT.parents[2]).as_posix()}: rule 3 (ports and adapters): "
        f"it imports '{name}'. {do}"
        for name in sorted(imported)
    ]


def _python_files(layer: str) -> list[Path]:
    return sorted((SOURCE_ROOT / layer).rglob("*.py"))


@pytest.mark.parametrize("path", _python_files("domain"), ids=lambda path: path.name)
def test_domain_does_not_depend_on_outer_layers(path: Path) -> None:
    forbidden = (
        "story_game.application",
        "story_game.api",
        "story_game.infrastructure",
    )

    assert _violations(path, forbidden, "The domain stays independent of outer layers.") == []


@pytest.mark.parametrize(
    "path", _python_files("application"), ids=lambda path: path.name
)
def test_application_does_not_depend_on_outer_adapters(path: Path) -> None:
    forbidden = ("story_game.api", "story_game.infrastructure")

    assert _violations(path, forbidden, "Define a port in the application layer instead.") == []


@pytest.mark.parametrize("path", _python_files("api"), ids=lambda path: path.name)
def test_api_uses_infrastructure_only_in_composition_root(path: Path) -> None:
    if path == SOURCE_ROOT / "api" / "app.py":
        return

    assert _violations(
        path,
        ("story_game.infrastructure",),
        "Take a port; only the composition root (api/app.py) wires infrastructure.",
    ) == []


@pytest.mark.parametrize(
    "path", _python_files("infrastructure"), ids=lambda path: path.name
)
def test_infrastructure_does_not_depend_on_the_api(path: Path) -> None:
    assert _violations(
        path,
        ("story_game.api",),
        "Move what both need into the application or domain layer.",
    ) == []


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("story_game.infrastructure.image.client", "import story_game.api.app"),
        ("story_game.infrastructure.image.client", "from story_game.api import app"),
        ("story_game.infrastructure.image.client", "from story_game import api"),
        ("story_game.infrastructure.image.client", "from ...api.app import create_app"),
        ("story_game.infrastructure.image.client", "from ... import api"),
        ("story_game.infrastructure.image.__init__", "from ...api import app"),
        ("story_game.infrastructure.client", "def late():\n    from ..api import app"),
    ],
)
def test_an_import_of_a_forbidden_layer_is_found(module: str, source: str) -> None:
    assert _forbidden(module, source, ("story_game.api",)) != set()


@pytest.mark.parametrize(
    "source",
    [
        "from .api import Api",
        "from ..configuration import api_settings",
        "from story_game.application import ports",
        "import story_game.apiary",
    ],
)
def test_an_allowed_import_is_not_reported(source: str) -> None:
    assert _forbidden("story_game.infrastructure.image.client", source, ("story_game.api",)) == set()
