from __future__ import annotations

import pytest

pytest.importorskip("psycopg")

from story_game.application.prompt_sets import DEFAULT_PROMPT_SET  # noqa: E402
from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401


@pytest.fixture
def active_set(postgres_store):  # noqa: F811
    from story_game.infrastructure.persistence.postgres import PostgresActivePromptSetStore

    _, connections = postgres_store
    with connections.connect() as connection:
        connection.execute("DELETE FROM active_prompt_set")
    try:
        yield PostgresActivePromptSetStore(connections)
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM active_prompt_set")


def test_without_a_choice_the_default_set_is_active(active_set) -> None:  # type: ignore[no-untyped-def]
    assert active_set.active_label() == DEFAULT_PROMPT_SET


def test_the_chosen_label_is_stored_and_replaced(active_set) -> None:  # type: ignore[no-untyped-def]
    active_set.set_active_label("gemini", "admin")
    assert active_set.active_label() == "gemini"

    active_set.set_active_label("chatgpt", "admin")
    assert active_set.active_label() == "chatgpt"

    active_set.set_active_label(DEFAULT_PROMPT_SET, "admin")
    assert active_set.active_label() == DEFAULT_PROMPT_SET
