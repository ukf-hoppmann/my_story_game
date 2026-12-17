from __future__ import annotations

from datetime import UTC, datetime

from story_game.application.contracts import Failure, Success
from story_game.application.image_catalog import (
    CatalogUpsertCounts,
    ImageCatalogData,
    ImageCatalogError,
    ImageCatalogErrorKind,
    ImageCatalogStoreError,
    ImageLoraEntry,
    ImageModelEntry,
    ImportImageCatalog,
    ImportImageCatalogRequest,
    ListImageCatalog,
    ListImageCatalogRequest,
    PromptStyle,
    SkippedCatalogEntry,
    SkippedEntryKind,
)

NOW = datetime(2026, 12, 17, tzinfo=UTC)
MODEL = ImageModelEntry("a.modal", "A", "a", PromptStyle.TAGS)
LORA = ImageLoraEntry("x.safetensors", "X", "sdxl", 0.8, ("a.modal",))
SKIPPED = SkippedCatalogEntry(SkippedEntryKind.MODEL, "v.modal", "nicht verwendet")


class FakeParser:
    def __init__(self, result) -> None:
        self.result = result
        self.text = None

    def parse(self, text):
        self.text = text
        return self.result


class FakeStore:
    def __init__(self) -> None:
        self.data = None
        self.broken = False

    def upsert(self, data, now):
        if self.broken:
            raise ImageCatalogStoreError("down")
        self.data = (data, now)
        return CatalogUpsertCounts(1, 0, 1, 0)

    def list_models(self):
        if self.broken:
            raise ImageCatalogStoreError("down")
        return (MODEL,)

    def list_loras(self):
        return (LORA,)


def test_an_import_parses_stores_and_reports_skipped_entries() -> None:
    data = ImageCatalogData((MODEL,), (LORA,), (SKIPPED,))
    parser, store = FakeParser(Success(data)), FakeStore()

    result = ImportImageCatalog(parser, store, lambda: NOW).apply(
        ImportImageCatalogRequest("toml text", "admin")
    )

    assert isinstance(result, Success)
    assert parser.text == "toml text"
    assert store.data == (data, NOW)
    assert result.data.counts == CatalogUpsertCounts(1, 0, 1, 0)
    assert result.data.skipped == (SKIPPED,)


def test_a_parser_failure_is_returned_and_nothing_is_stored() -> None:
    error = ImageCatalogError(ImageCatalogErrorKind.INVALID_DOCUMENT, "kaputt")
    store = FakeStore()

    result = ImportImageCatalog(FakeParser(Failure(error)), store, lambda: NOW).apply(
        ImportImageCatalogRequest("x", "admin")
    )

    assert result == Failure(error)
    assert store.data is None


def test_a_store_failure_becomes_a_typed_failure() -> None:
    store = FakeStore()
    store.broken = True

    result = ImportImageCatalog(
        FakeParser(Success(ImageCatalogData((), ()))), store, lambda: NOW
    ).apply(ImportImageCatalogRequest("x", "admin"))

    assert result.error.kind is ImageCatalogErrorKind.STORE_UNAVAILABLE


def test_importing_the_same_file_twice_is_repeatable() -> None:
    operation = ImportImageCatalog(
        FakeParser(Success(ImageCatalogData((MODEL,), (LORA,)))), FakeStore(), lambda: NOW
    )

    first = operation.apply(ImportImageCatalogRequest("x", "admin"))
    second = operation.apply(ImportImageCatalogRequest("x", "admin"))

    assert isinstance(first, Success) and isinstance(second, Success)


def test_listing_returns_models_and_loras_or_a_store_failure() -> None:
    store = FakeStore()
    operation = ListImageCatalog(store)

    listed = operation.apply(ListImageCatalogRequest())
    store.broken = True
    failed = operation.apply(ListImageCatalogRequest())

    assert (listed.data.models, listed.data.loras) == ((MODEL,), (LORA,))
    assert failed.error.kind is ImageCatalogErrorKind.STORE_UNAVAILABLE
