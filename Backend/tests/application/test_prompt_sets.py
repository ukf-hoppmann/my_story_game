"""Prompt sets: several prompt texts of one package version, one active at a time."""

from __future__ import annotations

from dataclasses import replace

from datetime import UTC, datetime, timedelta

from story_game.application import Failure, Success
from story_game.application.llm import PromptPackage
from story_game.application.prompt_management import (
    ArchivePromptOption,
    ArchivePromptOptionRequest,
    CreatePromptOption,
    CreatePromptOptionRequest,
    ListPromptEntries,
    ListPromptEntriesRequest,
    PromptEntryKind,
    PromptEntryRef,
    PromptPackageReference,
    ResetPromptText,
    ResetPromptTextRequest,
    PromptVersionSource,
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
from tests.prompt_set_fixtures import prompt_root_with_sets

PROMPT_ROOT = prompt_root_with_sets()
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
        self.writer = ActiveSetPromptWriter(self.raw, self.raw, self.active)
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


class _NoUsage:
    """No game uses any option."""

    def is_option_used(self, category_id: str, option_id: str) -> bool:
        return False


def _option_text(world: _World, key: str) -> str | None:
    result = ListPromptEntries(world.reader).apply(ListPromptEntriesRequest(PACKAGE, VERSION))
    assert isinstance(result, Success)
    return next(
        (
            row.entry.text
            for row in result.data
            if row.entry.kind is PromptEntryKind.OPTION and row.entry.key == key
        ),
        None,
    )


def _create_option(world: _World, option_id: str, text: str):  # type: ignore[no-untyped-def]
    return CreatePromptOption(world.reader, world.writer, StableId.new, world.clock).apply(
        CreatePromptOptionRequest(PACKAGE, VERSION, "tone", option_id, text, ADMIN)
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


def test_the_set_catalog_lists_the_sets_of_version_one() -> None:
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


def test_selecting_an_unknown_set_is_refused_and_changes_nothing() -> None:
    world = _World()

    result = world.choose("nope")

    assert isinstance(result, Failure)
    assert result.error.kind is PromptSetErrorKind.NOT_FOUND
    assert world.active.label == DEFAULT_PROMPT_SET


def test_an_option_added_under_the_default_is_visible_in_every_set_with_its_default_text() -> None:
    world = _World()
    assert isinstance(_create_option(world, "eigen", "Mein Ton"), Success)

    world.choose("gemini")

    assert _option_text(world, "tone/eigen") == "Mein Ton"


def test_an_option_the_set_has_shows_the_text_of_the_set_not_of_the_default() -> None:
    world = _World()
    shipped = "tone/balanced"
    default_text = _option_text(world, shipped)

    world.choose("gemini")
    gemini_text = _option_text(world, shipped)

    gemini_package = FilePromptSetCatalog(PROMPT_ROOT).load_set(PACKAGE, VERSION, "gemini")
    expected = gemini_package.category("tone").option("balanced").description
    assert gemini_text == expected
    assert default_text == FilePromptPackageCatalog(PROMPT_ROOT).load(
        PACKAGE, VERSION
    ).category("tone").option("balanced").description


def test_editing_a_fallback_option_under_a_set_changes_only_that_set() -> None:
    world = _World()
    _create_option(world, "eigen", "Mein Ton")
    world.choose("gemini")

    UpdatePromptText(world.reader, world.writer, StableId.new, world.clock).apply(
        UpdatePromptTextRequest(PACKAGE, VERSION, PromptEntryKind.OPTION, "tone/eigen", "Anders", ADMIN)
    )

    assert _option_text(world, "tone/eigen") == "Anders"
    world.choose("chatgpt")
    assert _option_text(world, "tone/eigen") == "Mein Ton"
    world.choose(DEFAULT_PROMPT_SET)
    assert _option_text(world, "tone/eigen") == "Mein Ton"


def test_an_option_created_while_a_set_is_active_belongs_to_the_default_and_every_set() -> None:
    world = _World()
    world.choose("gemini")

    assert isinstance(_create_option(world, "neu", "Neuer Ton"), Success)

    assert _option_text(world, "tone/neu") == "Neuer Ton"
    world.choose("chatgpt")
    assert _option_text(world, "tone/neu") == "Neuer Ton"
    world.choose(DEFAULT_PROMPT_SET)
    assert _option_text(world, "tone/neu") == "Neuer Ton"


def test_archiving_an_option_under_a_set_removes_it_everywhere() -> None:
    world = _World()
    _create_option(world, "eigen", "Mein Ton")
    world.choose("gemini")
    UpdatePromptText(world.reader, world.writer, StableId.new, world.clock).apply(
        UpdatePromptTextRequest(PACKAGE, VERSION, PromptEntryKind.OPTION, "tone/eigen", "Anders", ADMIN)
    )

    archived = ArchivePromptOption(world.source, world.reader, world.writer, _NoUsage()).apply(
        ArchivePromptOptionRequest(PACKAGE, VERSION, "tone", "eigen")
    )

    assert isinstance(archived, Success)
    assert _option_text(world, "tone/eigen") is None
    world.choose(DEFAULT_PROMPT_SET)
    assert _option_text(world, "tone/eigen") is None


def test_the_history_of_an_entry_falls_back_to_the_default_when_the_set_has_none() -> None:
    world = _World()
    _create_option(world, "eigen", "Mein Ton")
    world.choose("gemini")

    history = world.reader.list_history(PACKAGE, VERSION, PromptEntryKind.OPTION, "tone/eigen")

    assert [row.entry.text for row in history] == ["Mein Ton"]


def test_a_failing_label_store_becomes_a_typed_failure() -> None:
    world = _World()
    world.active.fail = True

    result = world.choose("gemini")

    assert isinstance(result, Failure)
    assert result.error.kind is PromptSetErrorKind.STORE_UNAVAILABLE


class _UpdatedSets:
    """The sets after an update changed one task text."""

    def __init__(self, inner, text: str) -> None:  # type: ignore[no-untyped-def]
        self._inner, self._text = inner, text

    def references(self):  # type: ignore[no-untyped-def]
        return self._inner.references()

    def load_set(self, package_id: str, version: str, label: str) -> PromptPackage:
        package = self._inner.load_set(package_id, version, label)
        return replace(
            package,
            tasks=tuple(
                replace(task, text=self._text) if task.id == TASK else task
                for task in package.tasks
            ),
        )


NEW_SET_TEXT = "Verbesserter Satztext aus dem Update"


def _restart_sets(world: _World) -> None:
    result = SeedPromptPackages(
        PromptSetSeedSource(_UpdatedSets(world.sets, NEW_SET_TEXT)),
        world.raw,
        world.raw,
        StableId.new,
        world.clock,
    ).apply(SeedPromptPackagesRequest())
    assert isinstance(result, Success)


def test_a_start_renews_a_never_edited_set_entry_and_keeps_the_history() -> None:
    world = _World()
    world.choose("gemini")

    _restart_sets(world)

    assert world.text() == NEW_SET_TEXT
    history = world.raw.list_history(PACKAGE, "1@gemini", PromptEntryKind.TASK, TASK)
    assert [row.entry.text for row in history] == [NEW_SET_TEXT, _set_text("gemini")]
    assert history[0].source is PromptVersionSource.TOML_SEED
    assert history[0].created_by is None
    rows_before = list(world.raw.rows)
    _restart_sets(world)
    assert world.raw.rows == rows_before


def test_a_start_keeps_a_set_entry_edited_in_the_ui() -> None:
    world = _World()
    world.choose("gemini")
    world.edit("Eigener Satztext")

    _restart_sets(world)

    assert world.text() == "Eigener Satztext"


def test_a_start_renews_a_set_entry_that_was_reset() -> None:
    world = _World()
    world.choose("gemini")
    world.edit("Eigener Satztext")
    reset = ResetPromptText(world.source, world.reader, world.writer, StableId.new, world.clock)
    assert isinstance(
        reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, None, ADMIN)), Success
    )

    _restart_sets(world)

    assert world.text() == NEW_SET_TEXT
