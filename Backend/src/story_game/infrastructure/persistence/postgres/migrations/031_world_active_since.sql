-- The turn since which a fact or entity is active; tidying spares what is new.
-- NULL means old, without a grace period: existing rows stay NULL.
ALTER TABLE world_entities
    ADD COLUMN active_since INTEGER CHECK (active_since >= 1);

ALTER TABLE world_facts
    ADD COLUMN active_since INTEGER CHECK (active_since >= 1);
