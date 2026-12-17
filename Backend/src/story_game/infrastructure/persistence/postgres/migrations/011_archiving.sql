-- Rewinding a run archives instead of deleting (persistence rule 3,
-- architecture rule 10): later turns, summary segments and scene images get
-- archived_at; readers ignore archived rows.
ALTER TABLE story_turns ADD COLUMN archived_at TIMESTAMPTZ;
ALTER TABLE story_summary_segments ADD COLUMN archived_at TIMESTAMPTZ;
ALTER TABLE scene_images ADD COLUMN archived_at TIMESTAMPTZ;

-- A turn number is unique only among active turns, so a re-narrated turn can
-- reuse the number of the archived one. (run_id, resulting_revision) stays
-- unique: revisions are never reused.
ALTER TABLE story_turns DROP CONSTRAINT story_turns_run_id_sequence_key;
CREATE UNIQUE INDEX story_turns_active_sequence_idx
    ON story_turns (run_id, sequence) WHERE archived_at IS NULL;

-- Segments get their own key; the chain position is unique among active ones.
ALTER TABLE story_summary_segments
    ADD COLUMN segment_id UUID NOT NULL DEFAULT gen_random_uuid();
ALTER TABLE story_summary_segments DROP CONSTRAINT story_summary_segments_pkey;
ALTER TABLE story_summary_segments ADD PRIMARY KEY (segment_id);
CREATE UNIQUE INDEX story_summary_segments_active_through_idx
    ON story_summary_segments (run_id, through_sequence) WHERE archived_at IS NULL;

-- An archived input keeps the turn it answered (its history); only a done
-- input must have one. The unnamed check of migration 010 is replaced.
DO $$
DECLARE
    check_name TEXT;
BEGIN
    FOR check_name IN
        SELECT conname FROM pg_constraint
        WHERE conrelid = 'player_inputs'::regclass AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%turn_id IS NOT NULL%'
    LOOP
        EXECUTE format('ALTER TABLE player_inputs DROP CONSTRAINT %I', check_name);
    END LOOP;
END $$;
ALTER TABLE player_inputs ADD CONSTRAINT player_inputs_turn_id_status_check
    CHECK ((status = 'done') <= (turn_id IS NOT NULL)
           AND (turn_id IS NULL OR status IN ('done', 'archived')));

CREATE INDEX scene_images_run_turn_idx ON scene_images (run_id, turn_sequence);
