-- The admin's choice of the active prompt set (a removable, test-only feature).
-- At most one row; no row means the default set (the version's own prompts).
-- The sets themselves live in system_prompts under package_version
-- '<version>@<label>'; the default keeps the plain version.
CREATE TABLE active_prompt_set (
    id BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (id),
    label TEXT NOT NULL CHECK (btrim(label) <> ''),
    updated_at TIMESTAMPTZ NOT NULL,
    updated_by TEXT NOT NULL CHECK (updated_by <> '')
);
