-- Scene-image prompt entries: a new entry kind (the image style of an option)
-- and directives that may be empty ("no effect"). Other kinds stay non-empty.
ALTER TABLE system_prompts DROP CONSTRAINT system_prompts_entry_kind_check;
ALTER TABLE system_prompts ADD CONSTRAINT system_prompts_entry_kind_check
    CHECK (entry_kind IN ('task', 'option', 'directive', 'image_style'));
ALTER TABLE system_prompts DROP CONSTRAINT system_prompts_entry_text_check;
ALTER TABLE system_prompts ADD CONSTRAINT system_prompts_entry_text_check
    CHECK (entry_kind = 'directive' OR btrim(entry_text) <> '');
