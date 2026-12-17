-- The admin's image-generation setting: versioned and append-only, exactly one
-- active row (like llm_task_settings). Without a row the configured defaults
-- apply. model_key and the LoRA files refer to the image catalog by name; they
-- are checked by the application when saved, not by foreign keys, so a setting
-- keeps its history even if a catalog entry is later removed.
CREATE TABLE image_generation_settings (
    version_id UUID PRIMARY KEY,
    model_key TEXT NOT NULL CHECK (btrim(model_key) <> ''),
    loras JSONB NOT NULL DEFAULT '[]'::jsonb,
    max_loras INTEGER NOT NULL CHECK (max_loras BETWEEN 1 AND 10),
    refine_enabled BOOLEAN NOT NULL,
    refine_model_key TEXT,
    refine_strength DOUBLE PRECISION NOT NULL CHECK (refine_strength BETWEEN 0.1 AND 0.8),
    negative_prompt TEXT,
    refine_negative_prompt TEXT,
    created_at TIMESTAMPTZ NOT NULL,
    created_by TEXT CHECK (created_by IS NULL OR created_by <> ''),
    is_active BOOLEAN NOT NULL
);

CREATE UNIQUE INDEX image_generation_settings_one_active_idx
    ON image_generation_settings (is_active)
    WHERE is_active;

CREATE INDEX image_generation_settings_history_idx
    ON image_generation_settings (created_at DESC);
