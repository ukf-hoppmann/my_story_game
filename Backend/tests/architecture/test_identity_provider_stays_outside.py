"""Only the provider profile and the setting that chooses it may name an identity provider."""

from __future__ import annotations

from pathlib import Path

import pytest

SOURCE_ROOT = Path(__file__).parents[2] / "src" / "story_game"
ALLOWED = ("infrastructure/auth/", "api/config.py")


@pytest.mark.parametrize("provider", ["keycloak", "auth0"])
def test_no_other_file_names_the_provider(provider: str) -> None:
    naming = [
        path.relative_to(SOURCE_ROOT).as_posix()
        for path in SOURCE_ROOT.rglob("*.py")
        if provider in path.read_text(encoding="utf-8").lower()
    ]

    assert [name for name in naming if not name.startswith(ALLOWED)] == []
