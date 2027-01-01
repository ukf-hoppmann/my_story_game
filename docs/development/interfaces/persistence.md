# Interface: Persistence

## Purpose

PostgreSQL stores completed `GameRun` / `GameState` data, scene images, versioned system prompts, the per-task model choice, the global world-tracking switch, the summary interval, the turn schedule, the scene-image automation rule and the selected image account. The application sees only narrow ports (`application/ports.py` and the ports of the prompt-management, model-settings, image-accounts, scene-image, scene-image-automation, story-summary, turn-schedule and world-tracking packages); it must not depend on PostgreSQL details. Owner: infrastructure layer, `Backend/src/story_game/infrastructure/persistence/postgres/` (SQL in `migrations/`). Proposals before confirmation are not stored in PostgreSQL (see [http-api.md](./http-api.md)).

## Use

### Ports and adapters

| Port (application) | Adapter | Operations |
|---|---|---|
| `PlayerInputStore` | `PostgresPlayerInputStore` (`player_input_store.py`) | `create_pending(NewPlayerInput)`, `mark_failed(run_id, input_id, PlayerInputFailure)`, `get(run_id, input_id)`, `open_input(run_id)`, `archive_failed(run_id) -> int`, `fail_all_pending(failure) -> int` |
| `GameRunCreator`, `ContinuationOptionsReader`, `GameRunReader`, `GameStateReader`, `ConfigurationRevisionWriter`, `StateChangeWriter`, `CompletedTurnWriter`, `RunRewinder`, `PlayableRunLister` | `PostgresGameStore` (`store.py`) | `create(run, state, continuation_options=())`, `load_continuation_options(run_id)`, `load_run`, `load_state(run_id, revision=None)`, `update_configuration`, `commit_changes`, `commit_turn`, `rewind(RewindPersistenceRequest)`, `list_for_member(issuer, subject)` |
| scene-image reader/writer | `PostgresSceneImageStore` (`scene_image_store.py`) | pending/complete/fail images, archive, list, load content |
| `PromptVersionReader`/`Writer`, `PromptOptionUsage`, `PromptPackageCatalog` | `PostgresPromptStore`, `PostgresPromptOptionUsage`, `DbPromptPackageCatalog` (`prompt_store.py`) | versioned prompts, archive/restore/purge |
| `ModelSettingsReader`/`Writer` | `PostgresModelSettingsStore` (`model_settings_store.py`) | versioned per-task model choice |
| `WorldTrackingSettingReader`/`Writer` | `PostgresWorldTrackingStore` (`world_tracking_store.py`) | single-row switch |
| `TurnScheduleSettingReader`/`Writer` | `PostgresTurnScheduleStore` (`turn_schedule_store.py`) | single-row turn schedule |
| `StorySummarySettingReader`/`Writer` | `PostgresStorySummarySettingStore` (`story_summary_setting_store.py`) | single-row summary interval |
| `SceneImageAutomationSettingReader`/`Writer` | `PostgresSceneImageAutomationStore` (`scene_image_automation_store.py`) | single-row automation rule |
| `ImageAccountSelectionReader`/`Writer` | `PostgresImageAccountSelectionStore` (`image_account_store.py`) | single-row account selection |

A stored state that cannot be read back is a `GameStateConsistencyError` in `load_state`, `update_configuration`, `commit_changes` and `commit_turn`.

Store failures use the application errors `GameStateStoreError`, `GameStateNotFoundError`, `GameStateConflictError`, `GameStateConsistencyError` (re-exported in `infrastructure/persistence/errors.py` as `PersistenceError`, `PersistenceNotFoundError`, `PersistenceConflictError`, `PersistenceConsistencyError`).

`GameStateTurnInProgressError` (subclass of `GameStateConflictError`, `PersistenceTurnInProgressError`) reports a rewind or a change outside a turn (`commit_changes`) blocked by a `pending` input.

Application operations that write: `CreateGameRun`, `UpdateGameConfiguration`, `EditRunCharacter`, `AbandonGoal`, `ReopenGoal`, `ChangeGoalStages`, `RemoveGoalEntry`, `RecheckMainQuest`, `StartMainQuest` (through `commit_changes`), `CommitCompletedTurn`, `RewindStoryToInput`; `ProposeGameRun` writes nothing; `ConfirmGameRunProposal` and `StartPlaythrough` create runs through `CreateGameRun`. Details of those operations: [application-composition.md](./application-composition.md).

### Schema

Migrations are `001_initial.sql` … `032_world_inactive_reason.sql`. Identity and reference columns use the native `UUID` type. Provider `issuer`/`subject`, prompt package id/version and prompt-profile option ids are `TEXT`.

| Table | Content |
|---|---|
| `game_runs` | `run_id` (PK), `name` (non-empty, **not unique**), `status` (`draft`/`active`/`paused`/`completed`), `current_revision`, `continuation_options` (JSONB array of strings, default `[]`, migration 016: the latest suggested next moves, not canonical), `created_at`, `updated_at` |
| `game_run_members` | `(run_id, issuer, subject)` PK, `game_role` (`owner`/`player`); index `game_run_members_issuer_subject_idx` on `(issuer, subject)` supports run listing |
| `game_run_member_controlled_entities` | Ordered controlled entities per membership (0..n): PK `(run_id, issuer, subject, entity_id)`, unique `(run_id, issuer, subject, position)`, FK only to `game_run_members` |
| `game_state_revisions` | `(run_id, revision)`, `previous_revision` (`revision - 1`, `NULL` for revision 1), `committed_at` |
| `game_state_configurations` | Per revision: `language`, the ten prompt-profile columns (`genre`, `tone` nullable, `prose_style`, `perspective`, `pacing`, `length`, `control_mode`, `player_agency`, `consequence`, `challenge`, `content_profile`), `narrative_boundaries` (JSONB), `prompt_package_id`, `prompt_package_version`. No general style ids, no model references. `quests_enabled` (`BOOLEAN NOT NULL DEFAULT TRUE`, migration 027). |
| `world_entities`, `world_links`, `world_facts` (`world_entities` and `world_facts` carry `inactive_at`, NULL = active, and `active_since`, NULL = old (migration 031); `world_entities.inactive_reason` is `used_up`, `left` or `tidied`, NULL = active or unknown (migration 032); `world_facts.lifetime` is `permanent` (default) or `scene`; `world_entities.profile` is JSONB with only the filled profile fields and, when set, `edited_by_user` and `name_settled`; default `{}`, migration 021; `gender` holds the `Gender` value, and in older rows free text, of which only the German words of the choice are still read, anything else as not known), `world_knowledge`, `world_rules`, `world_goals` (`status` also `abandoned`; `started_at`, `ended_at` as `INTEGER`, NULL or at least 1; migration 027), `world_goal_owners` (the owning characters in order), `world_goal_stages` (`text`, `target` 1–5, in order) and `world_goal_stage_entries` (`name`, `counted_at`, in order; migration 028, which gave every existing goal one stage named like its title, a completed one with an entry at its end), `world_scene_locations` | Relational snapshot of the `WorldState` per `(run_id, revision)`; order kept in `position` columns |
| `story_state_metadata` | Per revision: `current_turn_sequence`, and the opening (`initialization_prompt`, `initialization_narration`, `initialization_completed_at`; all three set or all three null) |
| `story_turns` | Each completed turn exactly once: `turn_id`, `sequence`, `player_input` (NULL for a turn without input, otherwise non-empty), `narration`, `based_on_revision`, `resulting_revision`, `completed_at`, `archived_at` (set when a rewind archived the turn). The reader joins `player_inputs` (`turn_id`) to fill `StoryTurn.input_id` and ignores archived turns. Unique `(run_id, resulting_revision)`; unique `(run_id, sequence)` only among active turns (partial index `story_turns_active_sequence_idx`); check `resulting_revision = based_on_revision + 1`. |
| `player_inputs` | One row per player input, stored before the first model call: `input_id` (PK, created by the application), `run_id` (FK `game_runs`, cascade), `issuer`/`subject`, `text` (NULL when the player let the story continue, otherwise non-empty and trimmed; migration 022), `status` (`pending`/`done`/`failed`/`archived`), `error_kind` + `error_message` (set exactly when `failed`), `timeout_seconds` (only with `error_kind = model_timeout`), `turn_id` (set when `done`, kept when `archived`, otherwise null; FK `(run_id, turn_id)` to `story_turns`), `created_at`, `updated_at`, `archived_at` (set exactly when `archived`). Partial unique index: at most one `pending` row per run. Migration 010 turns every existing turn into a `done` input with `input_id = turn_id`, owned by the run owner. |
| `story_summary_segments` | Immutable chain: `segment_id` (UUID PK), `run_id`, `from_sequence`, `through_sequence`, `text`, `based_on_revision`, `archived_at`. `(run_id, through_sequence)` is unique only among active segments (partial index). |
| `scene_images` | See [Scene images](#scene-images) |
| `system_prompts` | See [System prompts](#system-prompts) |
| `llm_task_settings` | See [Model choice per task](#model-choice-per-task) |
| `world_tracking_setting` | Single row (`id BOOLEAN PRIMARY KEY CHECK (id)`), `enabled`, `updated_at`, `updated_by`; no row means enabled |
| `turn_schedule_setting` | Single row (`id BOOLEAN PRIMARY KEY CHECK (id)`), `max_parallel_calls` (1 to 4), `summary_alongside_extraction`, `updated_at`, `updated_by`; no row means 4 calls with the summary alongside |
| `story_summary_setting` | Single row (`id BOOLEAN PRIMARY KEY CHECK (id)`), `turn_interval` (1 to 20), `updated_at`, `updated_by`; no row means the interval of `app.toml`; migration 024 |
| `scene_image_automation_setting` | Single row (`id BOOLEAN PRIMARY KEY CHECK (id)`), `enabled`, `every_turns` (1 to 50), `updated_at`, `updated_by`; no row means off, every 5 turns |
| `image_accounts` | Accounts entered by an admin: `account_id`, `label`, `sealed` (address and token, Fernet), `created_at`, `updated_at`; migration 029 |
| `image_account_selection` | Single row (`id BOOLEAN PRIMARY KEY CHECK (id)`), `account_id`, `updated_at`, `updated_by`; no row means the first configured account; migration 025. Only the id is stored here, so it can name an account that no longer exists |
| `login_attempts` | Logins waiting for the provider's answer: `state` (PK), `nonce`, `code_verifier`, `return_to`, `expires_at`, `app_challenge` (only for a login of the app, migration 033); taken once with `DELETE … RETURNING`; migration 030 |
| `login_handovers` | Finished logins of the app waiting for their session: `code_key` (PK, SHA-256 of the one-time code, never the code itself), `app_challenge`, `issuer`, `subject`, `username`, `logout_hint`, `expires_at` (2 minutes); taken once with `DELETE … RETURNING`, expired rows are deleted when a new one is added; migration 033. No roles are handed over |
| `login_sessions` | Signed-in browsers and apps: `session_key` (PK, SHA-256 of the session id, never the id itself), `issuer`, `subject`, `username`, `roles` (`TEXT[]`), `logout_hint` (the ID token, only for the provider's logout), `created_at`, `last_used_at`, `expires_at` (`NULL` only for the app: no maximum age), `kind` (`browser`, the default and all rows before migration 033, or `app`); migrations 030 and 033. Deleted on logout; when a session is created, expired rows and those unused beyond the idle limit of their kind are deleted (expired `login_attempts` when a login starts). No access or refresh token is stored |
| `schema_migrations` | `version`, `applied_at` (written by the migration runner) |

There are no tables for workflow status, model calls, raw responses, extractions, memory snapshots, proposed change sets or validation results. Workflow status is not part of `GameRun` or `GameState`.

### Snapshot versus append-only

- `WorldState` and the configuration are stored as a complete relational snapshot **per revision**.
- Turn texts (`story_turns`) and summary segments (`story_summary_segments`) are appended **once** and not copied per revision (`StorySnapshotWriter.append_turn`, `append_summary_segment`). Loading revision N assembles the `StoryState` from the turns with `resulting_revision <= N`, the segments with `based_on_revision <= N` (both only when not archived) and the revision's `story_state_metadata`.
- Snapshot-internal references are bound by composite foreign keys to the same `(run_id, revision)`. Goal owners and scene locations are therefore stored in their own ordered tables (`world_goal_owners`, `world_scene_locations`) instead of JSON lists. The first `world_scene_locations` row (`position` 0) is the primary scene location. The table is not a duplicate of the `located_in` rows in `world_links` (where an entity is versus where the narration looks; in `director` control mode they legitimately differ).
- `game_run_member_controlled_entities.entity_id` has no foreign key to `world_entities`: a membership is not revisioned while an entity row always belongs to one snapshot. The domain checks the assignment (`GameState.validate_members`), the application re-checks it on load.
- Identity at the provider, prompt package id/version and profile option ids are stored as text; PostgreSQL does not own their identity.

### Identity

- All game-owned ids are UUIDs created in application code (`StableId.new()`, `uuid4`) before persistence. There is no database-side id generation.
- `GameRun.name` is a display name, not unique and independent of `run_id`.
- The API accepts and returns ids as canonical UUID strings; a non-UUID id in a path or body is rejected with 422 ([http-api.md](./http-api.md)).

### Scene images

Table `scene_images`: `image_id` (PK), `run_id` (`ON DELETE CASCADE`), `turn_sequence` (≥ 0), `status` (`pending`/`ready`/`failed`), `model`, `refine`, `refine_model`, `refine_strength`, `prompt_style`, `loras` (JSONB), `negative_prompt`, `refine_negative_prompt` (migration `015`), `account_id` (migration `025`: the account the image was planned for, null for older images or when none was configured), `width`, `height`, `seed`, `prompt`, `compact_prompt`, `error_message`, `image` (`bytea`), `content_type`, `created_at`, `completed_at`, `archived_at`. Indexes on `(run_id, created_at DESC)` and `(run_id, turn_sequence)`. Every reader (`get`, `list_for_run`, `load_content`, `find_active`) ignores archived images. `archive(image_id, archived_at)` sets `archived_at` once (user trash action, besides the rewind archiving); bytes and prompts stay.

- Not part of the canonical `GameState`: no revision reference, no state entry.
- Check constraints: `ready` iff image data and content type are present; `failed` iff `error_message` is present; `pending` iff `completed_at` is null.
- Reads are scoped to the `run_id` only; the membership is checked by the calling application operation, not by the adapter.

### System prompts

Table `system_prompts` is the runtime source of prompts; the TOML files under `Backend/prompts/` only seed it. One row is one version of one entry: `version_id` (UUID), `package_id`, `package_version`, `entry_kind` (`task`/`option`/`directive`), `entry_key` (task id, `<category>/<option>`, directive id), `entry_text`, `sort_position`, `is_default` (default option of a category), `task_ids` (tasks of a directive, `TEXT[]`), `source` (`toml_seed`/`ui`/`toml_reset`), `created_at`, `created_by` (user name, fallback subject; empty for `toml_seed`), `is_active`.

- Append-only: an edit or reset deactivates the active row and inserts a new active row in the same transaction. A partial unique index (`system_prompts_one_active_idx`) enforces at most one active version per entry.
- Seed: at startup (`_seed_prompts` in `api/app.py`) every package under `STORY_GAME_PROMPT_ROOT` is brought up to date (`source = toml_seed`): missing entries are imported, and an active entry from `toml_seed` or `toml_reset` whose text differs from the file gets the file text as a new version. UI edits, the trash and entries without a file original stay.
- Reset inserts the TOML original as a new `toml_reset` version; edits stay in the history.
- Structure (categories, default options, directive assignment) comes from the TOML and is not editable. Exception: options may be added to `genre`, `tone`, `prose_style` (new row, `source = ui`, position after the last option).
- Lifecycle of an option: archive deactivates the active row without inserting a row (history kept); an entry without an active row is "archived". Restore reactivates its newest row. Purge deletes all rows of the entry and is allowed only when none is active. Only options that are not in the TOML and not selected in any `game_state_configurations` row (`genre`, `tone`, `prose_style`) can be archived.

### Model choice per task

Table `llm_task_settings`, same pattern as `system_prompts`: `version_id` (UUID), `task` (`story`/`extraction`/`summary`/`scene_image`), `model_ref` (logical model id from `configs/llm.toml`), `temperature` (0..2, optional), `max_output_tokens` (> 0, optional), `source`, `created_at`, `created_by`, `is_active`. Partial unique index `llm_task_settings_one_active_idx`: one active row per task.

- Seed: at startup each task without a stored version, and each task whose active setting is from `toml_seed` or `toml_reset` and differs from `[task_models]` and `[generation_options.<task>]` in `configs/llm.toml`, gets the file values as a new `toml_seed` version. A restart never overwrites a UI choice.
- Not in the database: providers, URLs, secrets and the model catalog (`configs/llm.toml`, `configs/llm.secrets.toml`). The runtime resolver reads the active row on every call and resolves `model_ref` against the freshly loaded catalog; a model missing there causes a configuration error.

### Migrations

`PostgresSchemaMigrator.migrate()` (`migrations.py`) applies the `*.sql` files of the `migrations/` directory in order, each exactly once per database, tracked in `schema_migrations(version, applied_at)`. The whole run is one transaction. The API runs it at startup when `STORY_GAME_AUTO_MIGRATE` is `true` (default). Manual run from `Backend/`:

```bash
export STORY_GAME_POSTGRES_DSN=postgresql://story_game:story_game_dev@localhost:5433/story_game
PYTHONPATH=src python -m story_game.infrastructure.persistence.postgres.migrate
```

The CLI exits with an error when `STORY_GAME_POSTGRES_DSN` is not set. The runner never re-runs an applied file, so a schema change is always a new file with the next number.

### Local PostgreSQL

`compose.yaml` defines the service `postgres` (PostgreSQL 16, database/user/password `story_game`/`story_game`/`story_game_dev`, host port `POSTGRES_HOST_PORT`, default `5433`, health check):

```bash
docker compose up --detach --wait postgres
```

The Compose `backend` service sets `STORY_GAME_AUTO_MIGRATE: "true"`. `./story-starter clean --yes` deletes the local database volume and restarts with an empty schema (destructive: removes all local runs).

## Behavior

### Write boundaries

| Operation | Persistence effect |
|---|---|
| `create(run, state)` | One transaction: run, members, controlled entities, revision 1, snapshot. |
| `update_configuration` | Locks the run head, checks the base revision, `GameState.reconfigure`, then new revision + snapshot + head update, in one transaction. No `StoryTurn`. |
| `commit_turn` | See [Turn atomicity](#turn-atomicity). |
| `list_for_member(issuer, subject)` | Reads only `game_runs` and `game_run_members` (no world snapshot), ordered by `updated_at` descending. |
| `rewind(request)` | See [Rewinding](#rewinding). |
| `load_state(run_id, revision=None)` | Current or historical revision; archived turns and segments are ignored. |

`ConfirmGameRunProposal` creates a `draft` run at revision 1 with the initiator as `owner`; every character decided as `player` is bound in `game_run_member_controlled_entities` (0..n). `StartPlaythrough` copies a `draft` run (same state, new `run_id`, revision 1, status `active`) through `CreateGameRun`; the source stays unchanged. Only a `draft` run can be a source, only by a member of that run (checked by `LoadGame`). Turns are accepted only for `active` runs; the application rejects a `draft` run before any model call.

### Turn atomicity

`commit_turn` (`store.py`) runs in a single transaction:

1. Lock the run head (`SELECT … FOR UPDATE` on `game_runs`).
2. Check the expected base revision (`_require_current`); mismatch raises `PersistenceConflictError`.
3. Load the current snapshot and `GameState.complete_turn(...)`.
4. Insert the new revision, write the world snapshot and configuration.
5. `append_turn` (the `StoryTurn`), and `append_summary_segment` when a segment was produced.
6. Set the turn's input (`CompletedTurnPersistenceRequest.input_id`) from `pending` to `done` and store its `turn_id`; if that input is not `pending`, the commit fails with `PersistenceConflictError` and rolls back.
7. Update the head (`current_revision`, `updated_at`) and replace `game_runs.continuation_options` with `CompletedTurnPersistenceRequest.continuation_options`.

Any conflict or error rolls everything back; a duplicate turn id (`UniqueViolation`) is reported as a conflict.

### Rewinding

`rewind(RewindPersistenceRequest(run_id, base_revision, input_id, reopen_input=False, replacement=None))` (`store.py`) runs in a single transaction and returns the new `GameState`:

1. Lock the run head and check `base_revision` (`PersistenceConflictError` otherwise).
2. Any `pending` input of the run: `PersistenceTurnInProgressError`.
3. The input must be `done` with an active turn, else `PersistenceNotFoundError`. Its turn gives the turn number `S` and the target revision (`based_on_revision`).
4. `GameState.rewound_to(target)`: new revision `current + 1` with world and story metadata of the target revision and the **current** configuration; characters the user edited keep their current name, aliases, description and profile; insert revision, snapshot and update the head.
5. Set `archived_at` on turns with `sequence >= S`, segments with `through_sequence >= S` and scene images with `turn_sequence >= S`; set the inputs of those turns (the target input included) and every `failed` input of the run to `archived`.

6. Set the input of the re-run, still in the same transaction: with `reopen_input` the target input goes back to `pending` (`turn_id`, `archived_at` and error fields cleared); with `replacement` (a `NewPlayerInput` of the same run) a new `pending` input is inserted and the target stays `archived`. Both are mutually exclusive (`ValueError`). An existing replacement id or a second `pending` input is a `PersistenceConflictError`. Any failure here rolls back the whole rewind, so a crash never leaves a rewound run without an open input.

The run's `continuation_options` are emptied in the same transaction. Nothing is deleted. After the rewind the next turn gets number `S` again. The rules (single member, no `pending` input, input of the run) are checked first by the Leaf `RewindStoryToInput`; an input without a turn (`failed`) is never handed to `rewind`: the Leaf calls the input store instead, whose `reopen_failed(run_id, input_id)` (`failed` → `pending`) and `replace_failed(run_id, input_id, new_input)` (archive + new `pending`) are one transaction each. The background turn starts only after the commit.

### Player inputs

`create_pending` is the only way to store an input; it raises `PersistenceConflictError` when the run already has a `pending` input or the id exists, and `PersistenceNotFoundError` for an unknown run. `mark_failed` changes only `pending` → `failed` (conflict otherwise, not found for an unknown input). `done` is set only by `commit_turn`. `open_input` returns the latest non-archived input that is `pending` or `failed`. `archive_failed(run_id)` sets every `failed` input of the run to `archived` (its error columns are cleared, because the table requires them to be set exactly when `failed`) and returns the count; `SubmitStoryTurn` calls it right before `create_pending`, as two separate calls, not one transaction. `fail_all_pending` is called once at API start (kind `interrupted`) and returns the number of inputs it failed. The application stores the input in `SubmitStoryTurn` (HTTP request), runs the turn in `BackgroundTurnRunner` and marks it `failed` in `ExecuteStoryTurn` (error kind of the failure, `model_timeout` with its limit, or `internal_error` for an unexpected exception).

All LLM calls happen before the commit and outside this transaction, so a failed or crashed turn leaves no trace and play resumes from the previous revision. Revision 1 and configuration-only revisions have no `StoryTurn`. A summary segment exists only at a configured summary boundary, is inserted once and is never updated.

### Other behavior

- Concurrent writers are serialized per run by the head lock; the loser of a base-revision race gets a conflict (HTTP 409 `revision_conflict`).
- Prompt edits and resets (deactivate the active row, insert the new one) and model-setting changes are each one transaction; a bulk removal over several options is not one transaction.
- Archived rows are not purged by any operation yet; no read path shows them.
- Scene-image writes are independent of revisions; deleting a run cascades to its images.

## Related

- [../architecture.md](../architecture.md): layer and dependency rules for ports and adapters.
- [./domain-model.md](./domain-model.md): the types that are stored.
- [./http-api.md](./http-api.md): endpoints that read and write these data.
- [./application-composition.md](./application-composition.md): operations behind the write boundaries.
- [../architecture/llm-integration.md](../architecture/llm-integration.md): world tracking switch and model resolution.
- Code: [postgres package](../../../Backend/src/story_game/infrastructure/persistence/postgres/), [migrations](../../../Backend/src/story_game/infrastructure/persistence/postgres/migrations/), [ports.py](../../../Backend/src/story_game/application/ports.py), [compose.yaml](../../../compose.yaml).
