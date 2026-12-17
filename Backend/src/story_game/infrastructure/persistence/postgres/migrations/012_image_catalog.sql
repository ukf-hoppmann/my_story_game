-- Image catalog (models and LoRAs), imported from a local file by the admin.
-- Nothing is deleted here; removal is a separate lifecycle task.
CREATE TABLE image_models (
    model_key TEXT PRIMARY KEY CHECK (btrim(model_key) <> ''),
    name TEXT NOT NULL CHECK (btrim(name) <> ''),
    adapter_name TEXT NOT NULL CHECK (btrim(adapter_name) <> ''),
    prompt_style TEXT NOT NULL CHECK (prompt_style IN ('tags', 'sentences')),
    lora_kind TEXT,
    steps INTEGER,
    guidance DOUBLE PRECISION,
    capabilities JSONB NOT NULL DEFAULT '[]'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE image_loras (
    file TEXT PRIMARY KEY CHECK (file ~ '^[^/\\.][^/\\]*\.safetensors$'),
    label TEXT NOT NULL CHECK (btrim(label) <> ''),
    source_name TEXT,
    lora_group TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL CHECK (btrim(kind) <> ''),
    strength DOUBLE PRECISION NOT NULL,
    min_strength DOUBLE PRECISION,
    max_strength DOUBLE PRECISION,
    trigger_words JSONB NOT NULL DEFAULT '[]'::jsonb,
    sensitive BOOLEAN NOT NULL DEFAULT FALSE,
    description TEXT NOT NULL DEFAULT '',
    assistant_notes TEXT NOT NULL DEFAULT '',
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE image_lora_models (
    lora_file TEXT NOT NULL REFERENCES image_loras (file),
    model_key TEXT NOT NULL REFERENCES image_models (model_key),
    PRIMARY KEY (lora_file, model_key)
);
