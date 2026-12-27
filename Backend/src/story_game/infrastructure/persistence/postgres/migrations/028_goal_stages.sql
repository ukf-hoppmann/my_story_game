-- Stages of a goal and what is counted for them, per revision like the goal.
CREATE TABLE world_goal_stages (
    run_id UUID NOT NULL,
    revision BIGINT NOT NULL,
    goal_id UUID NOT NULL,
    position INTEGER NOT NULL CHECK (position >= 0),
    text TEXT NOT NULL CHECK (text <> ''),
    target INTEGER NOT NULL CHECK (target BETWEEN 1 AND 5),
    PRIMARY KEY (run_id, revision, goal_id, position),
    FOREIGN KEY (run_id, revision, goal_id)
        REFERENCES world_goals (run_id, revision, goal_id) ON DELETE CASCADE
);

CREATE TABLE world_goal_stage_entries (
    run_id UUID NOT NULL,
    revision BIGINT NOT NULL,
    goal_id UUID NOT NULL,
    stage_position INTEGER NOT NULL,
    position INTEGER NOT NULL CHECK (position >= 0),
    name TEXT NOT NULL CHECK (name <> ''),
    counted_at INTEGER NOT NULL CHECK (counted_at >= 1),
    PRIMARY KEY (run_id, revision, goal_id, stage_position, position),
    FOREIGN KEY (run_id, revision, goal_id, stage_position)
        REFERENCES world_goal_stages (run_id, revision, goal_id, position)
        ON DELETE CASCADE
);

-- A goal from before has one stage named like its title; a completed one is
-- counted at the turn it ended with.
INSERT INTO world_goal_stages (run_id, revision, goal_id, position, text, target)
SELECT run_id, revision, goal_id, 0, title, 1 FROM world_goals;

INSERT INTO world_goal_stage_entries
    (run_id, revision, goal_id, stage_position, position, name, counted_at)
SELECT run_id, revision, goal_id, 0, 0, title, COALESCE(ended_at, 1)
FROM world_goals
WHERE status = 'completed';
