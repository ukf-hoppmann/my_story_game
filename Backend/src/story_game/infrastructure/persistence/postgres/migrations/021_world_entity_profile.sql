-- What is fixed about a character (age, gender, appearance, ...). Only filled
-- fields are stored; existing rows start with an empty profile.
ALTER TABLE world_entities
    ADD COLUMN profile JSONB NOT NULL DEFAULT '{}'::jsonb;
