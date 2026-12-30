from __future__ import annotations

from uuid import uuid4

import pytest

pytest.importorskip("psycopg")

from tests.persistence.test_postgres_persistence import postgres_store  # noqa: E402,F401


def test_rows_are_kept_and_replaced(postgres_store) -> None:  # noqa: F811
    from story_game.infrastructure.persistence.postgres import PostgresSealedAccountStore

    _, connections = postgres_store
    store = PostgresSealedAccountStore(connections)
    account_id = f"test-{uuid4().hex}"
    try:
        store.insert(account_id, "Erst", b"one")
        store.replace(account_id, "Dann", b"two")

        assert (account_id, "Dann", b"two") in store.list_rows()
    finally:
        with connections.connect() as connection:
            connection.execute("DELETE FROM image_accounts WHERE account_id = %s", (account_id,))
