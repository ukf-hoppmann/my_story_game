"""Every source file is assigned to an architecture scope or listed as a file without one.

The scope table lives in ``docs/development/architecture.md``. Paths are matched with the
harness hook's own parser and matcher, so the test sees what the hook sees.
"""

from __future__ import annotations

import sys
from pathlib import Path, PurePosixPath


PROJECT_ROOT = Path(__file__).parents[3]
RULES_FILE = PROJECT_ROOT / "docs" / "development" / "architecture.md"
SOURCE_ROOT = "Backend/src/story_game"
# Where scope paths may point; not the whole frontend, which holds node_modules.
SCOPED_FOLDERS = ("Backend", "Frontend-Web/src", "apk")

sys.path.append(str(PROJECT_ROOT / ".claude-harness" / "runtime" / "scripts"))
from architecture import match_path, parse_scopes  # noqa: E402

# Files without a scope. A folder is one entry; loose files are listed one by one.
_APPLICATION = f"{SOURCE_ROOT}/application"
FILES_WITHOUT_SCOPE = (
    f"{SOURCE_ROOT}/__init__.py",
    f"{SOURCE_ROOT}/api/**",
    f"{SOURCE_ROOT}/domain/**",
    f"{_APPLICATION}/__init__.py",
    f"{_APPLICATION}/comparison_key.py",
    f"{_APPLICATION}/contracts.py",
    f"{_APPLICATION}/diagnostics.py",
    f"{_APPLICATION}/diagnostics_reporting.py",
    f"{_APPLICATION}/extraction_trace.py",
    f"{_APPLICATION}/game_models.py",
    f"{_APPLICATION}/initialization_errors.py",
    f"{_APPLICATION}/initialization_models.py",
    f"{_APPLICATION}/initialization_policy.py",
    f"{_APPLICATION}/load_continuation_options.py",
    f"{_APPLICATION}/player_input.py",
    f"{_APPLICATION}/ports.py",
    f"{_APPLICATION}/profile_text.py",
    f"{_APPLICATION}/prompt_origin.py",
    f"{_APPLICATION}/proposal_trace.py",
    f"{_APPLICATION}/proposals.py",
    f"{_APPLICATION}/run_initiator.py",
    f"{_APPLICATION}/start_playthrough.py",
    f"{_APPLICATION}/start_playthrough_errors.py",
    f"{_APPLICATION}/authentication/**",
    f"{_APPLICATION}/game_state/**",
    f"{_APPLICATION}/image_accounts/**",
    f"{_APPLICATION}/image_catalog/**",
    f"{_APPLICATION}/model_settings/**",
    f"{_APPLICATION}/prompt_sets/**",
    f"{_APPLICATION}/scene_image/**",
    f"{_APPLICATION}/scene_image_automation/**",
    f"{_APPLICATION}/world_tracking/**",
    f"{SOURCE_ROOT}/infrastructure/__init__.py",
    f"{SOURCE_ROOT}/infrastructure/auth/**",
    f"{SOURCE_ROOT}/infrastructure/configuration/**",
    f"{SOURCE_ROOT}/infrastructure/diagnostics/**",
    f"{SOURCE_ROOT}/infrastructure/image/**",
)


def _files(folder: str) -> list[PurePosixPath]:
    """Files below a project folder, without interpreter caches and installed packages."""
    return sorted(
        PurePosixPath(path.relative_to(PROJECT_ROOT).as_posix())
        for path in (PROJECT_ROOT / folder).rglob("*")
        if path.is_file() and not {"__pycache__", "node_modules"} & set(path.parts)
    )


def _scope_patterns() -> list[str]:
    scopes, errors = parse_scopes(RULES_FILE.read_text(encoding="utf-8"))
    assert errors == []
    return [pattern for scope in scopes for pattern in scope.patterns]


def test_every_source_file_has_a_scope_or_is_listed_without_one() -> None:
    patterns = [*_scope_patterns(), *FILES_WITHOUT_SCOPE]

    unassigned = [
        path.as_posix()
        for path in _files(SOURCE_ROOT)
        if not any(match_path(pattern, path) for pattern in patterns)
    ]

    assert unassigned == [], (
        "Assign these files to a scope in docs/development/architecture.md "
        "or list them in FILES_WITHOUT_SCOPE."
    )


def test_every_scope_path_and_entry_matches_a_file() -> None:
    files = [path for folder in SCOPED_FOLDERS for path in _files(folder)]

    dead = [
        pattern
        for pattern in (*_scope_patterns(), *FILES_WITHOUT_SCOPE)
        if not any(match_path(pattern, path) for path in files)
    ]

    assert dead == []
