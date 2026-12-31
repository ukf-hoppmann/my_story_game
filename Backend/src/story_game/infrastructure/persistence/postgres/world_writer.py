"""Write the world portion of one immutable PostgreSQL state snapshot."""

from __future__ import annotations

from typing import Any

import psycopg

from story_game.domain import Goal, StateRevision, StableId, WorldState

from .row_mapping import (
    entity_values,
    fact_values,
    goal_values,
    knowledge_values,
    link_values,
    rule_values,
)


class WorldSnapshotWriter:
    """Persist world collections into a new revision without updating the head."""

    def write(
        self,
        connection: psycopg.Connection[Any],
        run_id: StableId,
        revision: StateRevision,
        world: WorldState,
    ) -> None:
        for position, entity in enumerate(world.entities):
            connection.execute(
                """
                INSERT INTO world_entities (
                    run_id, revision, position, entity_id, kind, label,
                    description, actor_role, conditions, aliases, inactive_at,
                    profile, active_since,
                    inactive_reason
                ) VALUES (
                    %(run_id)s, %(revision)s, %(position)s, %(entity_id)s,
                    %(kind)s, %(label)s, %(description)s, %(actor_role)s,
                    %(conditions)s, %(aliases)s, %(inactive_at)s,
                    %(profile)s, %(active_since)s,
                    %(inactive_reason)s
                )
                """,
                entity_values(run_id, revision.value, position, entity),
            )
        for position, link in enumerate(world.links):
            connection.execute(
                """
                INSERT INTO world_links (
                    run_id, revision, position, link_id, source_id, target_id,
                    kind, visibility_scope, visibility_actor_id, quantity,
                    description
                ) VALUES (
                    %(run_id)s, %(revision)s, %(position)s, %(link_id)s,
                    %(source_id)s, %(target_id)s, %(kind)s,
                    %(visibility_scope)s, %(visibility_actor_id)s, %(quantity)s,
                    %(description)s
                )
                """,
                link_values(run_id, revision.value, position, link),
            )
        for position, fact in enumerate(world.facts):
            connection.execute(
                """
                INSERT INTO world_facts (
                    run_id, revision, position, fact_id, statement, subject_id,
                    visibility_scope, visibility_actor_id, inactive_at, lifetime,
                    active_since
                ) VALUES (
                    %(run_id)s, %(revision)s, %(position)s, %(fact_id)s,
                    %(statement)s, %(subject_id)s,
                    %(visibility_scope)s, %(visibility_actor_id)s,
                    %(inactive_at)s, %(lifetime)s, %(active_since)s
                )
                """,
                fact_values(run_id, revision.value, position, fact),
            )
        for position, entry in enumerate(world.knowledge):
            connection.execute(
                """
                INSERT INTO world_knowledge (
                    run_id, revision, position, actor_id, fact_id,
                    learned_at, forgotten_at
                ) VALUES (
                    %(run_id)s, %(revision)s, %(position)s, %(actor_id)s,
                    %(fact_id)s, %(learned_at)s, %(forgotten_at)s
                )
                """,
                knowledge_values(run_id, revision.value, position, entry),
            )
        for position, rule in enumerate(world.rules):
            connection.execute(
                """
                INSERT INTO world_rules (
                    run_id, revision, position, rule_id, statement,
                    visibility_scope, visibility_actor_id
                ) VALUES (
                    %(run_id)s, %(revision)s, %(position)s, %(rule_id)s,
                    %(statement)s, %(visibility_scope)s,
                    %(visibility_actor_id)s
                )
                """,
                rule_values(run_id, revision.value, position, rule),
            )
        for position, goal in enumerate(world.goals):
            connection.execute(
                """
                INSERT INTO world_goals (
                    run_id, revision, position, goal_id, kind, title,
                    description, status, started_at, ended_at
                ) VALUES (
                    %(run_id)s, %(revision)s, %(position)s, %(goal_id)s,
                    %(kind)s, %(title)s, %(description)s, %(status)s,
                    %(started_at)s, %(ended_at)s
                )
                """,
                goal_values(run_id, revision.value, position, goal),
            )
            for relation_position, entity_id in enumerate(goal.owner_entity_ids):
                connection.execute(
                    """
                    INSERT INTO world_goal_owners (
                        run_id, revision, goal_id, position, entity_id
                    ) VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        run_id.value,
                        revision.value,
                        goal.id.value,
                        relation_position,
                        entity_id.value,
                    ),
                )
            self._write_stages(connection, run_id, revision, goal)
        for position, location_id in enumerate(world.scene_location_ids):
            connection.execute(
                """
                INSERT INTO world_scene_locations (
                    run_id, revision, position, location_id
                ) VALUES (%s, %s, %s, %s)
                """,
                (run_id.value, revision.value, position, location_id.value),
            )

    def _write_stages(
        self,
        connection: psycopg.Connection[Any],
        run_id: StableId,
        revision: StateRevision,
        goal: Goal,
    ) -> None:
        key = (run_id.value, revision.value, goal.id.value)
        for position, stage in enumerate(goal.stages):
            connection.execute(
                """
                INSERT INTO world_goal_stages (
                    run_id, revision, goal_id, position, text, target
                ) VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (*key, position, stage.text, stage.target),
            )
            for entry_position, entry in enumerate(stage.entries):
                connection.execute(
                    """
                    INSERT INTO world_goal_stage_entries (
                        run_id, revision, goal_id, stage_position, position,
                        name, counted_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (*key, position, entry_position, entry.name, entry.counted_at.value),
                )
