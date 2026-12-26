"""Reconstruct StoryState from revision metadata and append-only turns."""

from __future__ import annotations

from typing import Any
from uuid import UUID

import psycopg

from story_game.domain import (
    StateRevision,
    StoryInitialization,
    StorySequence,
    StoryState,
    StorySummarySegment,
    StoryTurn,
)

from .row_mapping import stable_id_from_row


class StorySnapshotReader:
    def read(
        self,
        connection: psycopg.Connection[Any],
        run_id: UUID,
        revision: int,
    ) -> StoryState:
        metadata = connection.execute(
            """
            SELECT * FROM story_state_metadata
            WHERE run_id = %s AND revision = %s
            """,
            (run_id, revision),
        ).fetchone()
        if metadata is None:
            raise KeyError("story_state_metadata")
        rows = connection.execute(
            """
            SELECT t.*, i.input_id AS answered_input_id
            FROM story_turns t
            LEFT JOIN player_inputs i
              ON i.run_id = t.run_id AND i.turn_id = t.turn_id
            WHERE t.run_id = %s AND t.resulting_revision <= %s
              AND t.archived_at IS NULL
            ORDER BY t.sequence
            """,
            (run_id, revision),
        ).fetchall()
        turns = tuple(
            StoryTurn(
                stable_id_from_row(row, "turn_id"),
                StorySequence(int(row["sequence"])),
                None if row["player_input"] is None else str(row["player_input"]),
                str(row["narration"]),
                StateRevision(int(row["based_on_revision"])),
                StateRevision(int(row["resulting_revision"])),
                row["completed_at"],
                None
                if row["answered_input_id"] is None
                else stable_id_from_row(row, "answered_input_id"),
            )
            for row in rows
        )
        segment_rows = connection.execute(
            """
            SELECT * FROM story_summary_segments
            WHERE run_id = %s AND based_on_revision <= %s
              AND archived_at IS NULL
            ORDER BY through_sequence
            """,
            (run_id, revision),
        ).fetchall()
        summaries = tuple(
            StorySummarySegment(
                StorySequence(int(row["from_sequence"])),
                StorySequence(int(row["through_sequence"])),
                str(row["text"]),
                StateRevision(int(row["based_on_revision"])),
            )
            for row in segment_rows
        )
        initialization = (
            None
            if metadata["initialization_narration"] is None
            else StoryInitialization(
                str(metadata["initialization_prompt"]),
                str(metadata["initialization_narration"]),
                metadata["initialization_completed_at"],
            )
        )
        return StoryState(
            turns=turns,
            summaries=summaries,
            current_turn_sequence=int(metadata["current_turn_sequence"]),
            initialization=initialization,
        )
