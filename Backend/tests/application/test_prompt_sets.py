"""Prompt sets: several prompt texts of one package version, one active at a time."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from story_game.application import Failure, Success
from story_game.application.llm import PromptPackage
from story_game.application.prompt_management import (
    ListPromptEntries,
    ListPromptEntriesRequest,
    PromptEntryKind,
    PromptEntryRef,
    PromptPackageReference,
    ResetPromptText,
    ResetPromptTextRequest,
    SeedPromptPackages,
    SeedPromptPackagesRequest,
    UpdatePromptText,
    UpdatePromptTextRequest,
)
from story_game.application.prompt_sets import (
    DEFAULT_PROMPT_SET,
    ActiveSetPackageSource,
    ActiveSetPromptReader,
    ActiveSetPromptWriter,
    ListPromptSets,
    ListPromptSetsRequest,
    PromptSetErrorKind,
    PromptSetReference,
    PromptSetSeedSource,
    PromptSetStoreError,
    SelectPromptSet,
    SelectPromptSetRequest,
    split_stored_version,
    stored_package_version,
)
from story_game.domain import StableId
from story_game.infrastructure.llm import FilePromptPackageCatalog, FilePromptSetCatalog
from tests.application.prompt_store_double import InMemoryPromptStore

PROMPT_ROOT = Path(__file__).parents[2] / "prompts"
PACKAGE = "story.base"
VERSION = "1"
TASK = "story_generation"
ADMIN = "admin"


class _Clock:
    def __init__(self) -> None:
        self._now = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self._now += timedelta(minutes=1)
        return self._now


class _ActiveLabel:
    """Reader and writer of the active label, in memory."""

    def __init__(self) -> None:
        self.label = DEFAULT_PROMPT_SET
        self.fail = False

    def active_label(self) -> str:
        if self.fail:
            raise PromptSetStoreError("down")
        return self.label

    def set_active_label(self, label: str, editor: str) -> None:
        if self.fail:
            raise PromptSetStoreError("down")
        self.label = label


class _World:
    def __init__(self) -> None:
        self.files = FilePromptPackageCatalog(PROMPT_ROOT)
        self.sets = FilePromptSetCatalog(PROMPT_ROOT)
        self.raw = InMemoryPromptStore()
        self.active = _ActiveLabel()
        self.reader = ActiveSetPromptReader(self.raw, self.active)
        self.writer = ActiveSetPromptWriter(self.raw, self.active)
        self.source = ActiveSetPackageSource(self.files, self.sets, self.active)
        self.clock = _Clock()
        SeedPromptPackages(self.files, self.raw, self.raw, StableId.new, self.clock).apply(
            SeedPromptPackagesRequest()
        )
        SeedPromptPackages(
            PromptSetSeedSource(self.sets), self.raw, self.raw, StableId.new, self.clock
        ).apply(SeedPromptPackagesRequest())
        self.list_sets = ListPromptSets(self.sets, self.raw, self.active)
        self.select = SelectPromptSet(self.sets, self.raw, self.active)

    def choose(self, label: str):  # type: ignore[no-untyped-def]
        return self.select.apply(SelectPromptSetRequest(PACKAGE, VERSION, label, ADMIN))

    def edit(self, text: str):  # type: ignore[no-untyped-def]
        return UpdatePromptText(self.reader, self.writer, StableId.new, self.clock).apply(
            UpdatePromptTextRequest(PACKAGE, VERSION, PromptEntryKind.TASK, TASK, text, ADMIN)
        )

    def text(self) -> str:
        result = ListPromptEntries(self.reader).apply(ListPromptEntriesRequest(PACKAGE, VERSION))
        assert isinstance(result, Success)
        return next(
            row.entry.text
            for row in result.data
            if row.entry.kind is PromptEntryKind.TASK and row.entry.key == TASK
        )


def _default_text() -> str:
    return FilePromptPackageCatalog(PROMPT_ROOT).load(PACKAGE, VERSION).task(TASK).text


def _set_text(label: str) -> str:
    return FilePromptSetCatalog(PROMPT_ROOT).load_set(PACKAGE, VERSION, label).task(TASK).text


def test_stored_version_encoding_round_trips_and_keeps_the_default_unchanged() -> None:
    assert stored_package_version("1", DEFAULT_PROMPT_SET) == "1"
    assert stored_package_version("1", "gemini") == "1@gemini"
    assert split_stored_version("1") == ("1", DEFAULT_PROMPT_SET)
    assert split_stored_version("1@gemini") == ("1", "gemini")


def test_the_set_catalog_lists_the_shipped_sets_of_version_one() -> None:
    references = FilePromptSetCatalog(PROMPT_ROOT).references()

    assert PromptSetReference(PACKAGE, VERSION, "gemini") in references
    assert all(reference.package_version == VERSION for reference in references)
    assert all(reference.label != DEFAULT_PROMPT_SET for reference in references)


def test_the_set_catalog_loads_a_set_as_a_package_of_its_version() -> None:
    package = FilePromptSetCatalog(PROMPT_ROOT).load_set(PACKAGE, VERSION, "gemini")

    assert isinstance(package, PromptPackage)
    assert (package.id, package.version) == (PACKAGE, VERSION)


def test_the_seed_source_names_every_set_with_its_stored_version() -> None:
    source = PromptSetSeedSource(FilePromptSetCatalog(PROMPT_ROOT))

    assert PromptPackageReference(PACKAGE, "1@gemini") in source.references()
    assert source.load(PACKAGE, "1@gemini").task(TASK).text == _set_text("gemini")


def test_seeding_stores_every_set_next_to_the_default() -> None:
    world = _World()

    assert world.raw.list_active(PACKAGE, "1")
    assert world.raw.list_active(PACKAGE, "1@gemini")


def test_the_default_set_is_active_at_first_and_serves_the_original_text() -> None:
    assert _World().text() == _default_text()


def test_selecting_a_set_switches_what_the_scoped_reader_serves() -> None:
    world = _World()
    assert _set_text("gemini") != _default_text()

    assert isinstance(world.choose("gemini"), Success)
    assert world.text() == _set_text("gemini")

    assert isinstance(world.choose(DEFAULT_PROMPT_SET), Success)
    assert world.text() == _default_text()


def test_the_scoped_reader_reports_the_plain_version_not_the_stored_key() -> None:
    world = _World()
    world.choose("gemini")

    rows = world.reader.list_active(PACKAGE, VERSION)

    assert rows
    assert {row.package_version for row in rows} == {VERSION}


def test_an_edit_goes_only_to_the_active_set() -> None:
    world = _World()
    world.choose("gemini")

    assert isinstance(world.edit("Neu"), Success)

    assert world.text() == "Neu"
    world.choose(DEFAULT_PROMPT_SET)
    assert world.text() == _default_text()


def test_a_reset_restores_the_original_of_the_active_set() -> None:
    world = _World()
    world.choose("gemini")
    world.edit("Neu")

    reset = ResetPromptText(world.source, world.reader, world.writer, StableId.new, world.clock)
    result = reset.apply(
        ResetPromptTextRequest(
            PACKAGE, VERSION, PromptEntryRef(PromptEntryKind.TASK, TASK), ADMIN
        )
    )

    assert isinstance(result, Success)
    assert world.text() == _set_text("gemini")


def test_listing_shows_the_default_the_seeded_sets_and_the_active_one() -> None:
    world = _World()
    world.choose("gemini")

    result = world.list_sets.apply(ListPromptSetsRequest(PACKAGE, VERSION))

    assert isinstance(result, Success)
    assert result.data.active == "gemini"
    labels = [item.label for item in result.data.sets]
    assert labels[0] == DEFAULT_PROMPT_SET
    assert "gemini" in labels and "chatgpt" in labels
    assert all(item.missing_options == () for item in result.data.sets)


def test_selecting_an_unknown_set_is_refused_and_changes_nothing() -> None:
    world = _World()

    result = world.choose("nope")

    assert isinstance(result, Failure)
    assert result.error.kind is PromptSetErrorKind.NOT_FOUND
    assert world.active.label == DEFAULT_PROMPT_SET


def test_a_set_that_lacks_options_of_the_default_cannot_be_selected() -> None:
    world = _World()
    victim = next(
        row
        for row in world.raw.rows
        if row.package_version == "1@gemini" and row.entry.kind is PromptEntryKind.OPTION
    )
    world.raw.rows.remove(victim)

    result = world.choose("gemini")

    assert isinstance(result, Failure)
    assert result.error.kind is PromptSetErrorKind.INCOMPATIBLE
    assert victim.entry.key in result.error.message
    assert world.active.label == DEFAULT_PROMPT_SET
    listed = world.list_sets.apply(ListPromptSetsRequest(PACKAGE, VERSION))
    assert isinstance(listed, Success)
    gemini = next(item for item in listed.data.sets if item.label == "gemini")
    assert gemini.missing_options == (victim.entry.key,)


def test_a_failing_label_store_becomes_a_typed_failure() -> None:
    world = _World()
    world.active.fail = True

    result = world.choose("gemini")

    assert isinstance(result, Failure)
    assert result.error.kind is PromptSetErrorKind.STORE_UNAVAILABLE
