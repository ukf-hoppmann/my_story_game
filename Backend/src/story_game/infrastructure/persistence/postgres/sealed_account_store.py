"""PostgreSQL rows of the entered image accounts; the content arrives encrypted."""

from __future__ import annotations

import psycopg

from story_game.application.image_accounts import ImageAccountStoreError

from .connection import PostgresConnectionFactory


class PostgresSealedAccountStore:
    def __init__(self, connections: PostgresConnectionFactory) -> None:
        self._connections = connections

    def list_rows(self) -> tuple[tuple[str, str, bytes], ...]:
        try:
            with self._connections.connect() as connection:
                rows = connection.execute(
                    "SELECT account_id, label, sealed FROM image_accounts "
                    "ORDER BY created_at, account_id"
                ).fetchall()
        except psycopg.Error as error:
            raise ImageAccountStoreError(
                "Die Konten für Szenenbilder konnten nicht gelesen werden"
            ) from error
        return tuple((row["account_id"], row["label"], bytes(row["sealed"])) for row in rows)

    def insert(self, account_id: str, label: str, sealed: bytes) -> None:
        self._write(
            "INSERT INTO image_accounts (label, sealed, account_id) VALUES (%s, %s, %s)",
            (label, sealed, account_id),
        )

    def replace(self, account_id: str, label: str, sealed: bytes) -> None:
        self._write(
            "UPDATE image_accounts SET label = %s, sealed = %s, updated_at = now() "
            "WHERE account_id = %s",
            (label, sealed, account_id),
        )

    def _write(self, statement: str, values: tuple[str, bytes, str]) -> None:
        try:
            with self._connections.connect() as connection:
                with connection.transaction():
                    connection.execute(statement, values)
        except psycopg.Error as error:
            raise ImageAccountStoreError(
                "Das Konto für Szenenbilder konnte nicht gespeichert werden"
            ) from error


__all__ = ["PostgresSealedAccountStore"]
