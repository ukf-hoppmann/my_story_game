-- Global admin setting: create a scene image automatically every x turns.
-- At most one row; no row means the automation is off. It says only when an
-- image is due; how one is made is image_generation_settings.
CREATE TABLE scene_image_automation_setting (
    id BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (id),
    enabled BOOLEAN NOT NULL,
    every_turns INTEGER NOT NULL CHECK (every_turns BETWEEN 1 AND 50),
    updated_at TIMESTAMPTZ NOT NULL,
    updated_by TEXT NOT NULL CHECK (updated_by <> '')
);
