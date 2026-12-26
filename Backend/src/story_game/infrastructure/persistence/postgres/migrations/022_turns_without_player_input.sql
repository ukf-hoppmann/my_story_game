-- A turn may have no player input (the player lets the story continue): that is
-- NULL. The existing non-empty checks stay, so an empty text is still rejected.
ALTER TABLE player_inputs ALTER COLUMN text DROP NOT NULL;
ALTER TABLE story_turns ALTER COLUMN player_input DROP NOT NULL;
