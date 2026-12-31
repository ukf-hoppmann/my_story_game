-- Why an entity is no longer active; a used-up item never comes back. NULL for
-- active entities and for rows that left before this was stored.
ALTER TABLE world_entities
    ADD COLUMN inactive_reason TEXT
        CHECK (inactive_reason IN ('used_up', 'left', 'tidied'));
