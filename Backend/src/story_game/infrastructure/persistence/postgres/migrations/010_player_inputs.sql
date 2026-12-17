-- Player inputs are stored before the first model call (persistence rule 2).
-- A turn keeps its own copy of the text (story_turns is append-only).
CREATE TABLE player_inputs (
    input_id UUID PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES game_runs (run_id) ON DELETE CASCADE,
    issuer TEXT NOT NULL CHECK (issuer <> ''),
    subject TEXT NOT NULL CHECK (subject <> ''),
    text TEXT NOT NULL CHECK (text <> '' AND text = btrim(text)),
    status TEXT NOT NULL CHECK (status IN ('pending', 'done', 'failed', 'archived')),
    error_kind TEXT,
    error_message TEXT,
    timeout_seconds DOUBLE PRECISION CHECK (timeout_seconds > 0),
    turn_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    archived_at TIMESTAMPTZ,
    FOREIGN KEY (run_id, turn_id) REFERENCES story_turns (run_id, turn_id),
    CHECK ((status = 'failed') = (error_kind IS NOT NULL)),
    CHECK ((status = 'failed') = (error_message IS NOT NULL)),
    CHECK (timeout_seconds IS NULL OR error_kind = 'model_timeout'),
    CHECK ((status = 'done') = (turn_id IS NOT NULL)),
    CHECK ((status = 'archived') = (archived_at IS NOT NULL))
);

-- At most one running input per run.
CREATE UNIQUE INDEX player_inputs_one_pending_per_run_idx
    ON player_inputs (run_id) WHERE status = 'pending';

CREATE INDEX player_inputs_run_created_idx
    ON player_inputs (run_id, created_at DESC);

-- Every existing turn becomes a done input with the same id, attributed to the
-- run owner (falling back to the first member).
INSERT INTO player_inputs (
    input_id, run_id, issuer, subject, text, status, turn_id,
    created_at, updated_at
)
SELECT t.turn_id, t.run_id, m.issuer, m.subject, btrim(t.player_input), 'done',
       t.turn_id, t.completed_at, t.completed_at
FROM story_turns t
JOIN LATERAL (
    SELECT issuer, subject FROM game_run_members
    WHERE run_id = t.run_id
    ORDER BY (game_role = 'owner') DESC, issuer, subject
    LIMIT 1
) m ON TRUE;
