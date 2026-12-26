"""PostgreSQL adapter for the selected image account."""

from __future__ import annotations

import psycopg

from story_game.application.image_accounts import (
    ImageAccountSelection,
    ImageAccountSelectionReader,
    ImageAccountSelectionWriter,
    ImageAccountStoreError,
)

from .connection import PostgresConnectionFactory


class PostgresImageAccountSelectionStore(
    ImageAccountSelectionReader, ImageAccountSelectionWriter
):
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def load(self) -> ImageAccountSelection | None:
        try:
            with self._connections.connect() as connection:
                row = connection.execute(
                    "SELECT account_id, updated_at, updated_by FROM image_account_selection"
                ).fetchone()
        except psycopg.Error as error:
            raise ImageAccountStoreError(
                "Das Konto für Szenenbilder konnte nicht gelesen werden"
            ) from error
        if row is None:
            return None
        return ImageAccountSelection(row["account_id"], row["updated_at"], row["updated_by"])

    def save(self, selection: ImageAccountSelection) -> ImageAccountSelection:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    connection.execute(
                        """
                        INSERT INTO image_account_selection (
                            id, account_id, updated_at, updated_by
                        ) VALUES (TRUE, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            account_id = EXCLUDED.account_id,
                            updated_at = EXCLUDED.updated_at,
                            updated_by = EXCLUDED.updated_by
                        """,
                        (selection.account_id, selection.updated_at, selection.updated_by),
                    )
        except psycopg.Error as error:
            raise ImageAccountStoreError(
                "Das Konto für Szenenbilder konnte nicht gespeichert werden"
            ) from error
        return selection


__all__ = ["PostgresImageAccountSelectionStore"]
