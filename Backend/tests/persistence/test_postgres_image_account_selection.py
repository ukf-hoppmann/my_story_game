from __future__ import annotations

from datetime import UTC, datetime

import pytest

pytest.importorskip("psycopg")

from story_game.application.image_accounts import ImageAccountSelection  # noqa: E402
from tests.persistence.model_settings_isolation import parked_image_control  # noqa: E402
from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401

EDITED = datetime(2026, 12, 26, 12, tzinfo=UTC)


@pytest.fixture
def selection_store(postgres_store):  # noqa: F811
    """The store on an empty table; the developer's own row is put back after."""
    from story_game.infrastructure.persistence.postgres import (
        PostgresImageAccountSelectionStore,
    )

    _, connections = postgres_store
    with parked_image_control(connections):
        yield PostgresImageAccountSelectionStore(connections)


def test_an_empty_table_has_no_stored_selection(selection_store) -> None:
    assert selection_store.load() is None


def test_saving_twice_keeps_one_row_with_the_latest_values(selection_store) -> None:
    selection_store.save(ImageAccountSelection("privat", EDITED, "testadmin"))
    selection_store.save(ImageAccountSelection("studio", EDITED, "otheradmin"))

    assert selection_store.load() == ImageAccountSelection("studio", EDITED, "otheradmin")
