-- Global admin setting: which model calls of a turn run at the same time.
-- At most one row; no row means three calls with the summary alongside.
CREATE TABLE turn_schedule_setting (
    id BOOLEAN PRIMARY KEY DEFAULT TRUE CHECK (id),
    max_parallel_calls INTEGER NOT NULL CHECK (max_parallel_calls BETWEEN 1 AND 4),
    summary_alongside_extraction BOOLEAN NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    updated_by TEXT NOT NULL CHECK (updated_by <> '')
);
