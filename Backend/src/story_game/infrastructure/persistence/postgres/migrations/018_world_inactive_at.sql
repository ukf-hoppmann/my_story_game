-- Facts and entities that left the active world but stay as history. NULL
-- means active; otherwise the story sequence from which the row is history
-- only. Existing rows stay active.
ALTER TABLE world_entities
    ADD COLUMN inactive_at INTEGER CHECK (inactive_at >= 1);

ALTER TABLE world_facts
    ADD COLUMN inactive_at INTEGER CHECK (inactive_at >= 1);
