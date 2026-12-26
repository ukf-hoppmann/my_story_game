-- Global admin setting: summarize the story every x turns.
-- At most one row; no row means the interval of app.toml applies.
CREATE TABLE story_summary_setting (
    id BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (id),
    turn_interval INTEGER NOT NULL CHECK (turn_interval BETWEEN 1 AND 20),
    updated_at TIMESTAMPTZ NOT NULL,
    updated_by TEXT NOT NULL CHECK (updated_by <> '')
);
