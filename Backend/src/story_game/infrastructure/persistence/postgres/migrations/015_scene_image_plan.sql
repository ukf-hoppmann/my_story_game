-- A scene image stores the plan it was generated from (prompt style, LoRAs,
-- negative prompts), so a background run is self-contained and the image can
-- be reproduced. Existing rows keep NULL / an empty list; an unknown style is
-- read as sentences.
ALTER TABLE scene_images
    ADD COLUMN prompt_style TEXT CHECK (prompt_style IS NULL OR prompt_style IN ('tags', 'sentences')),
    ADD COLUMN loras JSONB NOT NULL DEFAULT '[]'::jsonb,
    ADD COLUMN negative_prompt TEXT,
    ADD COLUMN refine_negative_prompt TEXT;
