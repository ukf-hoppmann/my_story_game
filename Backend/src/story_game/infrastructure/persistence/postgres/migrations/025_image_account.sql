-- Global admin setting: which account at the image provider renders new images.
-- At most one row; no row means the first configured account. The accounts
-- themselves, with address and token, are configured on the server only.
CREATE TABLE image_account_selection (
    id BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (id),
    account_id TEXT NOT NULL CHECK (account_id <> ''),
    updated_at TIMESTAMPTZ NOT NULL,
    updated_by TEXT NOT NULL CHECK (updated_by <> '')
);

-- The account an image was planned for, part of its stored plan. NULL: the
-- image is older than this column, or no account was configured.
ALTER TABLE scene_images ADD COLUMN account_id TEXT;
