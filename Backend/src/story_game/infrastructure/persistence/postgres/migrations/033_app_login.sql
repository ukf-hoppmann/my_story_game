-- Login of the Android app.

-- Set for a login the app started: the hash of the secret only the app knows.
ALTER TABLE login_attempts ADD COLUMN app_challenge TEXT;

-- Existing sessions are browser sessions. A session of the app has no maximum age.
ALTER TABLE login_sessions
    ADD COLUMN kind TEXT NOT NULL DEFAULT 'browser' CHECK (kind IN ('browser', 'app')),
    ALTER COLUMN expires_at DROP NOT NULL,
    ADD CONSTRAINT login_sessions_browser_expires CHECK (kind = 'app' OR expires_at IS NOT NULL);

-- Finished logins of the app that wait to be exchanged for a session; each works
-- once. "code_key" is a hash of the one-time code.
CREATE TABLE login_handovers (
    code_key TEXT PRIMARY KEY CHECK (code_key <> ''),
    app_challenge TEXT NOT NULL CHECK (app_challenge <> ''),
    issuer TEXT NOT NULL CHECK (issuer <> ''),
    subject TEXT NOT NULL CHECK (subject <> ''),
    username TEXT,
    logout_hint TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);
