-- Image accounts entered by an admin. "sealed" holds address and token,
-- encrypted with a key that is not in the database.
CREATE TABLE image_accounts (
    account_id TEXT PRIMARY KEY CHECK (account_id <> ''),
    label TEXT NOT NULL CHECK (label <> ''),
    sealed BYTEA NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
