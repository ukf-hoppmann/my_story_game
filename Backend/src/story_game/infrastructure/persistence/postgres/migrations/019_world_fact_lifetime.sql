-- How long a fact counts: permanently, or until the scene changes. Existing
-- rows are permanent.
ALTER TABLE world_facts
    ADD COLUMN lifetime TEXT NOT NULL DEFAULT 'permanent'
        CHECK (lifetime IN ('permanent', 'scene'));
