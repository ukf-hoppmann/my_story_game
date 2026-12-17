"""Image style entries, empty directives and the additive seed of the prompt store."""

from __future__ import annotations

from story_game.application import Failure, Success
from story_game.application.prompt_management import (
    PromptEntry,
    PromptEntryKind,
    PromptEntryRef,
    PromptManagementErrorKind,
    PromptVersionSource,
    ResetPromptText,
    ResetPromptTextRequest,
    SeedPromptPackages,
    SeedPromptPackagesRequest,
    UpdatePromptText,
    UpdatePromptTextRequest,
    assemble_package,
    flatten_package,
)
from story_game.domain import StableId
from tests.application.test_prompt_lifecycle import ADMIN, PACKAGE, VERSION, _Clock, _Setup

import pytest


def style_ref(key: str) -> PromptEntryRef:
    return PromptEntryRef(PromptEntryKind.IMAGE_STYLE, key)


def updater(setup: _Setup) -> UpdatePromptText:
    return UpdatePromptText(setup.store, setup.store, StableId.new, _Clock())


def update(setup: _Setup, kind: PromptEntryKind, key: str, text: str):  # type: ignore[no-untyped-def]
    return updater(setup).apply(UpdatePromptTextRequest(PACKAGE, VERSION, kind, key, text, ADMIN))


def active_text(setup: _Setup, ref: PromptEntryRef) -> str | None:
    return next((v.entry.text for v in setup.store.list_active(PACKAGE, VERSION) if v.entry.ref == ref), None)


def test_the_shipped_package_is_seeded_with_styles_and_empty_directives() -> None:
    setup = _Setup()

    assert active_text(setup, style_ref("genre/dark_fantasy"))
    assert active_text(setup, PromptEntryRef(PromptEntryKind.DIRECTIVE, "image_restrictions")) == ""
    assert active_text(setup, PromptEntryRef(PromptEntryKind.TASK, "scene_image_prompt_tags"))


def test_flatten_and_assemble_keep_the_image_style_of_an_option() -> None:
    package = _Setup().source.load(PACKAGE, VERSION)

    rebuilt = assemble_package(PACKAGE, VERSION, flatten_package(package))

    assert rebuilt.category("genre").option("fantasy").image_style == package.category("genre").option("fantasy").image_style
    assert rebuilt.category("tone").option("balanced").image_style is None


def test_an_empty_text_is_allowed_for_a_directive_only() -> None:
    setup = _Setup()
    directive = PromptEntryRef(PromptEntryKind.DIRECTIVE, "image_additions")

    assert isinstance(update(setup, PromptEntryKind.DIRECTIVE, "image_additions", "Ein Labrador."), Success)
    assert active_text(setup, directive) == "Ein Labrador."
    assert isinstance(update(setup, PromptEntryKind.DIRECTIVE, "image_additions", "  "), Success)
    assert active_text(setup, directive) == ""
    refused = update(setup, PromptEntryKind.TASK, "scene_image_prompt", " ")
    assert isinstance(refused, Failure)
    assert refused.error.kind is PromptManagementErrorKind.INVALID_TEXT


def test_an_empty_directive_can_be_reset_to_the_shipped_text() -> None:
    setup = _Setup()
    update(setup, PromptEntryKind.DIRECTIVE, "image_additions", "Ein Labrador.")
    reset = ResetPromptText(setup.source, setup.store, setup.store, StableId.new, _Clock())

    result = reset.apply(
        ResetPromptTextRequest(PACKAGE, VERSION, PromptEntryRef(PromptEntryKind.DIRECTIVE, "image_additions"), ADMIN)
    )

    assert isinstance(result, Success)
    assert active_text(setup, PromptEntryRef(PromptEntryKind.DIRECTIVE, "image_additions")) == ""


def test_an_image_style_for_a_custom_option_is_created_by_the_first_edit() -> None:
    setup = _Setup()
    setup.add("noir", "genre")

    created = update(setup, PromptEntryKind.IMAGE_STYLE, "genre/noir", "Schwarzweiß, Regen.")

    assert isinstance(created, Success)
    assert created.data.source is PromptVersionSource.UI
    assert active_text(setup, style_ref("genre/noir")) == "Schwarzweiß, Regen."
    again = update(setup, PromptEntryKind.IMAGE_STYLE, "genre/noir", "Schwarzweiß, Neon.")
    assert isinstance(again, Success)
    assert active_text(setup, style_ref("genre/noir")) == "Schwarzweiß, Neon."


def test_an_image_style_for_an_unknown_option_is_refused() -> None:
    result = update(_Setup(), PromptEntryKind.IMAGE_STYLE, "genre/unknown", "Text")

    assert isinstance(result, Failure)
    assert result.error.kind is PromptManagementErrorKind.NOT_FOUND


def test_archiving_keeps_the_style_and_purging_removes_it_with_the_option() -> None:
    setup = _Setup()
    setup.add("noir", "genre")
    update(setup, PromptEntryKind.IMAGE_STYLE, "genre/noir", "Schwarzweiß.")

    setup.archive_one("noir", "genre")
    assert any(r.entry.ref == style_ref("genre/noir") for r in setup.store.rows)
    setup.restore_one("noir", "genre")
    assert active_text(setup, style_ref("genre/noir")) == "Schwarzweiß."

    setup.archive_one("noir", "genre")
    assert isinstance(setup.purge_one("noir", "genre"), Success)
    assert not any(r.entry.key == "genre/noir" for r in setup.store.rows)


def test_a_known_package_gets_only_the_missing_shipped_entries() -> None:
    setup = _Setup()
    update(setup, PromptEntryKind.TASK, "scene_image_prompt", "Mein eigener Text.")
    setup.store.rows[:] = [r for r in setup.store.rows if r.entry.key != "scene_image_prompt_tags"]
    seed = SeedPromptPackages(setup.source, setup.store, setup.store, StableId.new, _Clock())

    result = seed.apply(SeedPromptPackagesRequest())

    assert isinstance(result, Success)
    assert active_text(setup, PromptEntryRef(PromptEntryKind.TASK, "scene_image_prompt")) == "Mein eigener Text."
    assert active_text(setup, PromptEntryRef(PromptEntryKind.TASK, "scene_image_prompt_tags"))
    assert seed.apply(SeedPromptPackagesRequest()) == Success(type(result.data)(()))


def test_an_empty_task_or_option_entry_is_still_refused_by_the_value() -> None:
    with pytest.raises(ValueError):
        PromptEntry(PromptEntryKind.IMAGE_STYLE, "genre/x", " ", 0)
    PromptEntry(PromptEntryKind.DIRECTIVE, "image_additions", "", 0)
