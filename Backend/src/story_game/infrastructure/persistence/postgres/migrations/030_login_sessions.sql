-- Logins that were started and wait for the provider's answer; each works once.
CREATE TABLE login_attempts (
    state TEXT PRIMARY KEY CHECK (state <> ''),
    nonce TEXT NOT NULL,
    code_verifier TEXT NOT NULL,
    return_to TEXT NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);

-- Signed-in browsers. "session_key" is a hash; the session id itself is only
-- in the browser's cookie. Rows are deleted on logout and expiry.
CREATE TABLE login_sessions (
    session_key TEXT PRIMARY KEY CHECK (session_key <> ''),
    issuer TEXT NOT NULL CHECK (issuer <> ''),
    subject TEXT NOT NULL CHECK (subject <> ''),
    username TEXT,
    roles TEXT[] NOT NULL,
    logout_hint TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_used_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);
