-- Main quests: a switch per run, the period of a goal and its owning player
-- characters. No code has stored goals yet, so no related entities are kept.
ALTER TABLE game_state_configurations
    ADD COLUMN quests_enabled BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE world_goals
    DROP CONSTRAINT world_goals_status_check,
    ADD CONSTRAINT world_goals_status_check
        CHECK (status IN ('open', 'completed', 'failed', 'abandoned')),
    ADD COLUMN started_at INTEGER CHECK (started_at >= 1),
    ADD COLUMN ended_at INTEGER CHECK (ended_at >= 1);

CREATE TABLE world_goal_owners (
    run_id UUID NOT NULL,
    revision BIGINT NOT NULL,
    goal_id UUID NOT NULL,
    position INTEGER NOT NULL CHECK (position >= 0),
    entity_id UUID NOT NULL,
    PRIMARY KEY (run_id, revision, goal_id, entity_id),
    UNIQUE (run_id, revision, goal_id, position),
    FOREIGN KEY (run_id, revision, goal_id)
        REFERENCES world_goals (run_id, revision, goal_id) ON DELETE CASCADE,
    FOREIGN KEY (run_id, revision, entity_id)
        REFERENCES world_entities (run_id, revision, entity_id) ON DELETE CASCADE
);

DROP TABLE world_goal_related_entities;
