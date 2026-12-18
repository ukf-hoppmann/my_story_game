-- The suggested next moves of the latest turn (or of the opening), kept per
-- run so they survive a reload. Not canonical: never part of the game state.
-- Only the latest set counts; it is replaced by every committed turn and
-- emptied by a rewind. Existing runs start with none.
ALTER TABLE game_runs
    ADD COLUMN continuation_options JSONB NOT NULL DEFAULT '[]'::jsonb
        CHECK (jsonb_typeof(continuation_options) = 'array');
