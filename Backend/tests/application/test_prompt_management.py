from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from story_game.application import Failure, Success
from story_game.application.llm import InvalidPromptPackageError, PromptTask
from story_game.application.prompt_management import (
    CreatePromptOption,
    CreatePromptOptionRequest,
    ListPromptEntries,
    ListPromptEntriesRequest,
    ListPromptHistory,
    ListPromptHistoryRequest,
    PromptEntryKind,
    PromptEntryRef,
    PromptManagementErrorKind,
    PromptPackageReference,
    PromptStoreError,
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
from story_game.infrastructure.llm import FilePromptPackageCatalog
from tests.application.prompt_store_double import InMemoryPromptStore

PROMPT_ROOT = Path(__file__).parents[2] / "prompts"
PACKAGE = "story.base"
VERSION = "1"
REFERENCE = PromptPackageReference(PACKAGE, VERSION)
ADMIN = "testadmin"
TASK = PromptEntryRef(PromptEntryKind.TASK, "story_generation")
OPTION = PromptEntryRef(PromptEntryKind.OPTION, "tone/balanced")


class _Clock:
    def __init__(self) -> None:
        self._now = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self._now += timedelta(minutes=1)
        return self._now


class _Operations:
    def __init__(self) -> None:
        self.source = FilePromptPackageCatalog(PROMPT_ROOT)
        self.store = InMemoryPromptStore()
        clock = self.clock = _Clock()
        self.seed = SeedPromptPackages(self.source, self.store, self.store, StableId.new, clock)
        self.entries = ListPromptEntries(self.store)
        self.history = ListPromptHistory(self.store)
        self.update = UpdatePromptText(self.store, self.store, StableId.new, clock)
        self.reset = ResetPromptText(
            self.source, self.store, self.store, StableId.new, clock
        )

    def seeded(self) -> _Operations:
        assert isinstance(self.seed.apply(SeedPromptPackagesRequest()), Success)
        return self

    def edit(self, ref: PromptEntryRef, text: str):  # type: ignore[no-untyped-def]
        return self.update.apply(
            UpdatePromptTextRequest(PACKAGE, VERSION, ref.kind, ref.key, text, ADMIN)
        )

    def current_text(self, ref: PromptEntryRef) -> str:
        result = self.entries.apply(ListPromptEntriesRequest(PACKAGE, VERSION))
        assert isinstance(result, Success)
        return next(
            row.entry.text
            for row in result.data
            if (row.entry.kind, row.entry.key) == (ref.kind, ref.key)
        )

    def assembled(self):  # type: ignore[no-untyped-def]
        result = self.entries.apply(ListPromptEntriesRequest(PACKAGE, VERSION))
        assert isinstance(result, Success)
        return assemble_package(PACKAGE, VERSION, tuple(row.entry for row in result.data))


def _original():  # type: ignore[no-untyped-def]
    return FilePromptPackageCatalog(PROMPT_ROOT).load(PACKAGE, VERSION)


def test_flattening_and_assembling_a_package_round_trips() -> None:
    original = _original()

    assert assemble_package(PACKAGE, VERSION, flatten_package(original)) == original


def test_assembling_rejects_a_category_without_exactly_one_default_option() -> None:
    entries = [
        entry
        for entry in flatten_package(_original())
        if not (entry.kind == PromptEntryKind.OPTION and entry.is_default)
        or not entry.key.startswith("tone/")
    ]

    with pytest.raises(InvalidPromptPackageError):
        assemble_package(PACKAGE, VERSION, tuple(entries))


def test_seeding_imports_every_toml_package_into_an_empty_store() -> None:
    ops = _Operations()

    result = ops.seed.apply(SeedPromptPackagesRequest())

    assert isinstance(result, Success)
    assert result.data.seeded == (REFERENCE,)
    assert ops.assembled() == _original()
    assert {row.source for row in ops.store.rows} == {PromptVersionSource.TOML_SEED}
    assert all(row.created_by is None for row in ops.store.rows)


def test_seeding_again_changes_nothing_and_keeps_edits() -> None:
    ops = _Operations().seeded()
    ops.edit(TASK, "Geänderter Prompt")
    rows_before = list(ops.store.rows)

    result = ops.seed.apply(SeedPromptPackagesRequest())

    assert isinstance(result, Success)
    assert result.data.seeded == ()
    assert ops.store.rows == rows_before
    assert ops.current_text(TASK) == "Geänderter Prompt"


def test_an_edit_creates_a_new_active_version_and_deactivates_the_old_one() -> None:
    ops = _Operations().seeded()

    result = ops.edit(TASK, "  Neuer Prompt  ")

    assert isinstance(result, Success)
    assert result.data.entry.text == "Neuer Prompt"
    assert result.data.source == PromptVersionSource.UI
    assert result.data.created_by == "testadmin"
    assert result.data.is_active
    history = ops.history.apply(
        ListPromptHistoryRequest(PACKAGE, VERSION, TASK.kind, TASK.key)
    )
    assert isinstance(history, Success)
    assert [(row.source, row.is_active) for row in history.data] == [
        (PromptVersionSource.UI, True),
        (PromptVersionSource.TOML_SEED, False),
    ]
    assert history.data[1].entry.text == _original().task("story_generation").text


def test_an_edit_keeps_structure_and_every_other_entry_unchanged() -> None:
    ops = _Operations().seeded()

    ops.edit(OPTION, "Ausgewogene Stimmung")

    expected = _original()
    assembled = ops.assembled()
    assert assembled.tasks == expected.tasks
    assert assembled.directives == expected.directives
    tone = assembled.category("tone")
    assert tone.default_option_id == expected.category("tone").default_option_id
    assert tone.option("balanced").description == "Ausgewogene Stimmung"
    assert [option.id for option in tone.options] == [
        option.id for option in expected.category("tone").options
    ]


@pytest.mark.parametrize("text", ["", "   \n", "x" * 20001])
def test_an_invalid_text_is_rejected_and_nothing_is_written(text: str) -> None:
    ops = _Operations().seeded()
    rows_before = list(ops.store.rows)

    result = ops.edit(TASK, text)

    assert isinstance(result, Failure)
    assert result.error.kind == PromptManagementErrorKind.INVALID_TEXT
    assert ops.store.rows == rows_before


def test_editing_an_unknown_entry_is_not_found() -> None:
    ops = _Operations().seeded()

    result = ops.edit(PromptEntryRef(PromptEntryKind.TASK, "unknown"), "Text")

    assert isinstance(result, Failure)
    assert result.error.kind == PromptManagementErrorKind.NOT_FOUND


def test_saving_the_current_text_again_creates_no_new_version() -> None:
    ops = _Operations().seeded()
    ops.edit(TASK, "Text")
    rows_before = list(ops.store.rows)

    result = ops.edit(TASK, "Text")

    assert isinstance(result, Success)
    assert result.data.entry.text == "Text"
    assert ops.store.rows == rows_before


def test_resetting_an_entry_appends_the_original_as_a_new_version() -> None:
    ops = _Operations().seeded()
    ops.edit(TASK, "Geändert")

    result = ops.reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, TASK, ADMIN))

    assert isinstance(result, Success)
    assert [row.source for row in result.data] == [PromptVersionSource.TOML_RESET]
    assert ops.current_text(TASK) == _original().task("story_generation").text
    history = ops.history.apply(
        ListPromptHistoryRequest(PACKAGE, VERSION, TASK.kind, TASK.key)
    )
    assert isinstance(history, Success)
    assert [row.source for row in history.data] == [
        PromptVersionSource.TOML_RESET,
        PromptVersionSource.UI,
        PromptVersionSource.TOML_SEED,
    ]


def test_resetting_an_unchanged_entry_writes_nothing() -> None:
    ops = _Operations().seeded()
    rows_before = list(ops.store.rows)

    result = ops.reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, TASK, ADMIN))

    assert isinstance(result, Success)
    assert result.data == ()
    assert ops.store.rows == rows_before


def test_resetting_the_whole_package_restores_only_changed_entries() -> None:
    ops = _Operations().seeded()
    ops.edit(TASK, "Geändert 1")
    ops.edit(OPTION, "Geändert 2")
    untouched = PromptEntryRef(PromptEntryKind.TASK, "story_summary")
    untouched_history_before = len(
        ops.history.apply(
            ListPromptHistoryRequest(PACKAGE, VERSION, untouched.kind, untouched.key)
        ).data  # type: ignore[union-attr]
    )

    result = ops.reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, None, ADMIN))

    assert isinstance(result, Success)
    assert {(row.entry.kind, row.entry.key) for row in result.data} == {
        (TASK.kind, TASK.key),
        (OPTION.kind, OPTION.key),
    }
    assert ops.assembled() == _original()
    assert (
        len(
            ops.history.apply(
                ListPromptHistoryRequest(PACKAGE, VERSION, untouched.kind, untouched.key)
            ).data  # type: ignore[union-attr]
        )
        == untouched_history_before
    )


def test_listing_an_unknown_package_is_not_found() -> None:
    ops = _Operations()

    result = ops.entries.apply(ListPromptEntriesRequest(PACKAGE, VERSION))

    assert isinstance(result, Failure)
    assert result.error.kind == PromptManagementErrorKind.NOT_FOUND


def test_a_failing_store_becomes_a_typed_failure() -> None:
    ops = _Operations().seeded()
    ops.store.fail_with = PromptStoreError("db down")

    results = [
        ops.entries.apply(ListPromptEntriesRequest(PACKAGE, VERSION)),
        ops.history.apply(ListPromptHistoryRequest(PACKAGE, VERSION, TASK.kind, TASK.key)),
        ops.edit(TASK, "Text"),
        ops.reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, None, ADMIN)),
        ops.seed.apply(SeedPromptPackagesRequest()),
    ]

    for result in results:
        assert isinstance(result, Failure)
        assert result.error.kind == PromptManagementErrorKind.STORE_UNAVAILABLE


class _WithoutTask:
    """The shipped packages as they were before a task was added."""

    def __init__(self, inner, task_id: str) -> None:  # type: ignore[no-untyped-def]
        self._inner, self._task_id = inner, task_id

    def references(self):  # type: ignore[no-untyped-def]
        return self._inner.references()

    def load(self, package_id: str, version: str):  # type: ignore[no-untyped-def]
        package = self._inner.load(package_id, version)
        return replace(
            package,
            tasks=tuple(task for task in package.tasks if task.id != self._task_id),
        )


def test_seeding_adds_the_continuation_task_to_a_database_that_lacks_it() -> None:
    ops = _Operations()
    SeedPromptPackages(
        _WithoutTask(ops.source, "story_continuation"),
        ops.store,
        ops.store,
        StableId.new,
        _Clock(),
    ).apply(SeedPromptPackagesRequest())
    ops.edit(TASK, "Eigener Erzähl-Prompt")

    ops.seeded()

    assert ops.assembled().task("story_continuation") == _original().task(
        "story_continuation"
    )
    assert ops.current_text(TASK) == "Eigener Erzähl-Prompt"


class _WithRetiredTask:
    """The shipped packages as they were while a now removed task existed."""

    def __init__(self, inner, task_id: str) -> None:  # type: ignore[no-untyped-def]
        self._inner, self._task_id = inner, task_id

    def references(self):  # type: ignore[no-untyped-def]
        return self._inner.references()

    def load(self, package_id: str, version: str):  # type: ignore[no-untyped-def]
        package = self._inner.load(package_id, version)
        return replace(
            package, tasks=(*package.tasks, PromptTask(self._task_id, "Alter Text"))
        )


def test_a_database_with_a_retired_task_still_loads_and_resets() -> None:
    ops = _Operations()
    SeedPromptPackages(
        _WithRetiredTask(ops.source, "main_quest_opening"),
        ops.store,
        ops.store,
        StableId.new,
        _Clock(),
    ).apply(SeedPromptPackagesRequest())

    ops.seeded()

    assembled = ops.assembled()
    assert assembled.task("story_initialization") == _original().task(
        "story_initialization"
    )
    assert assembled.task("main_quest_next") == _original().task("main_quest_next")
    reset = ops.reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, None, ADMIN))
    assert reset == Success(())


def test_seeding_adds_the_main_quest_narration_to_a_database_that_lacks_it() -> None:
    ops = _Operations()
    SeedPromptPackages(
        _WithoutTask(ops.source, "main_quest_narration"),
        ops.store,
        ops.store,
        StableId.new,
        _Clock(),
    ).apply(SeedPromptPackagesRequest())

    ops.seeded()

    assert ops.assembled().task("main_quest_narration") == _original().task(
        "main_quest_narration"
    )


@pytest.mark.parametrize(
    "task_id", ["main_quest_check", "main_quest_next", "world_tidy"]
)
def test_seeding_adds_a_new_main_quest_task_to_a_database_that_lacks_it(
    task_id: str,
) -> None:
    ops = _Operations()
    SeedPromptPackages(
        _WithoutTask(ops.source, task_id),
        ops.store,
        ops.store,
        StableId.new,
        _Clock(),
    ).apply(SeedPromptPackagesRequest())

    ops.seeded()

    assert ops.assembled().task(task_id) == _original().task(task_id)


class _Updated:
    """The shipped packages after an update changed or dropped single entries."""

    def __init__(self, inner, *, task_texts=None, option_texts=None, without_tasks=()) -> None:  # type: ignore[no-untyped-def]
        self._inner = inner
        self._task_texts = task_texts or {}
        self._option_texts = option_texts or {}
        self._without_tasks = without_tasks

    def references(self):  # type: ignore[no-untyped-def]
        return self._inner.references()

    def load(self, package_id: str, version: str):  # type: ignore[no-untyped-def]
        package = self._inner.load(package_id, version)
        return replace(
            package,
            tasks=tuple(
                replace(task, text=self._task_texts.get(task.id, task.text))
                for task in package.tasks
                if task.id not in self._without_tasks
            ),
            categories=tuple(
                replace(
                    category,
                    options=tuple(
                        replace(
                            option,
                            description=self._option_texts.get(
                                f"{category.id}/{option.id}", option.description
                            ),
                        )
                        for option in category.options
                    ),
                )
                for category in package.categories
            ),
        )


NEW_TEXT = "Verbesserte Anweisung aus dem Update"


def _restart(ops: _Operations, **changes):  # type: ignore[no-untyped-def]
    """Seed again, as a later start with updated shipped files does."""
    result = SeedPromptPackages(
        _Updated(ops.source, **changes), ops.store, ops.store, StableId.new, ops.clock
    ).apply(SeedPromptPackagesRequest())
    assert isinstance(result, Success)
    return result.data


def _history(ops: _Operations, ref: PromptEntryRef):  # type: ignore[no-untyped-def]
    result = ops.history.apply(ListPromptHistoryRequest(PACKAGE, VERSION, ref.kind, ref.key))
    assert isinstance(result, Success)
    return [(v.entry.text, v.source, v.created_by) for v in result.data]


def test_a_start_renews_a_never_edited_entry_that_differs_from_the_shipped_original() -> None:
    ops = _Operations().seeded()
    old_text = ops.current_text(TASK)
    old_option = ops.current_text(OPTION)

    data = _restart(
        ops,
        task_texts={"story_generation": NEW_TEXT},
        option_texts={"tone/balanced": NEW_TEXT},
    )

    assert data.seeded == (REFERENCE,)
    assert ops.current_text(TASK) == NEW_TEXT
    assert ops.current_text(OPTION) == NEW_TEXT
    assert _history(ops, TASK) == [
        (NEW_TEXT, PromptVersionSource.TOML_SEED, None),
        (old_text, PromptVersionSource.TOML_SEED, None),
    ]
    assert _history(ops, OPTION)[1][0] == old_option


def test_a_renewal_keeps_the_structure_of_the_entry() -> None:
    ops = _Operations().seeded()

    _restart(ops, option_texts={"tone/balanced": NEW_TEXT})

    assembled = ops.assembled()
    assert assembled.categories == _Updated(
        ops.source, option_texts={"tone/balanced": NEW_TEXT}
    ).load(PACKAGE, VERSION).categories


def test_a_start_keeps_an_entry_edited_in_the_ui() -> None:
    ops = _Operations().seeded()
    ops.edit(TASK, "Eigener Text")
    rows_before = list(ops.store.rows)

    _restart(ops, task_texts={"story_generation": NEW_TEXT})

    assert ops.current_text(TASK) == "Eigener Text"
    assert ops.store.rows == rows_before


def test_a_start_renews_an_entry_that_was_reset_to_an_older_original() -> None:
    ops = _Operations().seeded()
    ops.edit(TASK, "Eigener Text")
    assert isinstance(
        ops.reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, TASK, ADMIN)), Success
    )

    _restart(ops, task_texts={"story_generation": NEW_TEXT})

    assert ops.current_text(TASK) == NEW_TEXT
    assert _history(ops, TASK)[0] == (NEW_TEXT, PromptVersionSource.TOML_SEED, None)


def test_a_start_keeps_own_options_and_the_trash() -> None:
    ops = _Operations().seeded()
    create = CreatePromptOption(ops.store, ops.store, StableId.new, ops.clock)
    for option_id in ("eigene", "verworfen"):
        assert isinstance(
            create.apply(
                CreatePromptOptionRequest(PACKAGE, VERSION, "tone", option_id, "Text", ADMIN)
            ),
            Success,
        )
    ops.store.deactivate_entry(PACKAGE, VERSION, PromptEntryKind.OPTION, "tone/verworfen")
    # Even a trashed entry the files ship stays where it is.
    ops.store.deactivate_entry(PACKAGE, VERSION, OPTION.kind, OPTION.key)
    rows_before = list(ops.store.rows)

    _restart(ops, option_texts={"tone/balanced": NEW_TEXT})

    assert ops.store.rows == rows_before


def test_a_start_keeps_an_entry_the_files_no_longer_ship() -> None:
    ops = _Operations().seeded()
    rows_before = list(ops.store.rows)

    _restart(ops, without_tasks=("story_generation",))

    assert ops.store.rows == rows_before


def test_a_second_start_without_changes_writes_nothing() -> None:
    ops = _Operations().seeded()
    _restart(ops, task_texts={"story_generation": NEW_TEXT})
    rows_before = list(ops.store.rows)

    data = _restart(ops, task_texts={"story_generation": NEW_TEXT})

    assert data.seeded == ()
    assert ops.store.rows == rows_before


class _WithOldTask:
    """The shipped packages as they were while the start had its own extraction."""

    def __init__(self, inner) -> None:  # type: ignore[no-untyped-def]
        self._inner = inner

    def references(self):  # type: ignore[no-untyped-def]
        return self._inner.references()

    def load(self, package_id: str, version: str):  # type: ignore[no-untyped-def]
        package = self._inner.load(package_id, version)
        return replace(
            package,
            tasks=(
                *(t for t in package.tasks if t.id != "worldstate_extraction_opening"),
                PromptTask("worldstate_initialization", "Alter Start-Prompt"),
            ),
        )


def test_a_database_with_the_removed_start_task_still_loads() -> None:
    ops = _Operations()
    SeedPromptPackages(
        _WithOldTask(ops.source), ops.store, ops.store, StableId.new, _Clock()
    ).apply(SeedPromptPackagesRequest())

    ops.seeded()

    package = ops.assembled()
    assert package.task("worldstate_extraction_opening") == _original().task(
        "worldstate_extraction_opening"
    )
    assert package.task("worldstate_initialization").text == "Alter Start-Prompt"
    assert isinstance(
        ops.reset.apply(ResetPromptTextRequest(PACKAGE, VERSION, None, ADMIN)), Success
    )
