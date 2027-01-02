# Interface: HTTP API

## Purpose

REST/JSON API of the backend (FastAPI, prefix `/api/v1`). It covers the full run lifecycle (propose, confirm, fork a playthrough, play turns, load, list, reconfigure), scene images, the global world-tracking switch, turn schedule and scene-image automation rule, admin management of prompts, per-task model choice and the image account, and frontend diagnostics. Owner: API layer, `Backend/src/story_game/api/` (routers in `api/routers/`, transport models in `api/schemas/`, error mapping in `api/errors.py`). The API only translates transport shapes and calls application operations; it holds no business rules.

## Use

### Conventions

- JSON in and out. All internal ids are UUIDs (`string`, `format: uuid`, canonical lower-case form). A path `run_id` that is not a UUID gives HTTP 422.
- Request models reject unknown fields (`extra="forbid"`) and strip surrounding whitespace from strings.
- Auth: a session of the backend, from one of two places. The website uses the cookie `story_game_session` (`credentials: "include"`); the Android app sends `Authorization: Bearer <session_token>` ([App login](#app-login)). A request with an `Authorization` header is judged by that header alone, never by the cookie too; the header takes only sessions of the app, the cookie only those of a browser, everything else is 401. No provider token is ever accepted. Public endpoints: `GET /health`, `GET /api/v1/prompt-profile`, `GET /api/v1/session` and `/api/v1/auth/**`. Everything else needs a valid session; `/api/v1/admin/**` additionally needs the role `admin`.
- Every writing request that relies on the session cookie, and `POST /api/v1/auth/logout` with it, needs an `Origin` header from `STORY_GAME_CORS_ALLOWED_ORIGINS`; otherwise 403 `forbidden`. A request with an `Authorization` header needs no `Origin`: a browser never adds that header on its own.
- CORS allows `STORY_GAME_CORS_ALLOWED_ORIGINS` and, fixed, the app's origin `https://localhost`. The latter is not one of the former: writing requests with a cookie stay refused from there.
- Interactive contract: `/docs` (Swagger UI), `/openapi.json`, `/redoc`.
- Local addresses: backend `http://localhost:8001` (`BACKEND_HOST_PORT` in `configs/docker/docker.env`) and, through the Compose proxy, `http://storygame.localhost/api/` (used by the frontend: one address for page and API) and `http://backend.storygame.localhost` (the whole backend, e.g. Swagger UI).

### Endpoints

| Method | Path | Auth | Success | Purpose |
|---|---|---|---|---|
| GET | `/health` | none | 200 `{"status":"ok","version":"<x.y.z>"}` | Liveness and the version of the installed backend package (fixed at image build, not read at run time). |
| GET | `/api/v1/prompt-profile` | none | 200 | Prompt catalog of the fixed package `story.base`/`1`; 500 if the package cannot be loaded. |
| GET | `/api/v1/session` | none | 200 `{authenticated, username, is_admin}` | Who is signed in; also 200 without a session. |
| GET | `/api/v1/auth/login?return_to=/path` or `?app_challenge=…` | none | 302 | Page navigation: start a login at the identity provider, for the website or the app. |
| GET | `/api/v1/auth/callback` | none | 303 | The provider's way back: creates the session, or for the app a one-time code. |
| POST | `/api/v1/auth/app/session` | none | 200 `{session_token}` | The app exchanges its one-time code for a session. |
| POST | `/api/v1/auth/logout` | none | 200 `{logout_url}` | End the session; also succeeds without one. |
| GET | `/api/v1/runs` | user | 200 `{runs: RunSummaryModel[]}` | Caller's `draft` templates and `active` playthroughs, ordered by `updated_at` descending. |
| GET | `/api/v1/runs/{run_id}` | member | 200 `GameDocument` | Current state, or a historical one with `?revision=N` (N ≥ 1). |
| POST | `/api/v1/runs/proposals` | user | 201 `RunProposalModel` | Generate an opening proposal. Persists nothing. |
| POST | `/api/v1/runs` | user | 201 `GameDocument` | Confirm a proposal as a `draft` run (revision 1). |
| POST | `/api/v1/runs/{run_id}/playthroughs` | member | 201 `GameDocument` | Fork a `draft` run into a new independent `active` run (new `run_id`, revision 1). |
| PATCH | `/api/v1/runs/{run_id}/configuration` | member | 200 `GameStateModel` | Replace language and the editable prompt profile as a new configuration revision. |
| PATCH | `/api/v1/runs/{run_id}/characters/{entity_id}` | member | 200 `GameStateModel` | Change a character's name, aliases, description and profile as a new revision without a turn. |
| POST | `/api/v1/runs/{run_id}/goals/{goal_id}/abandon` | member | 200 `GameStateModel` | Give up an open goal as a new revision without a turn. |
| POST | `/api/v1/runs/{run_id}/goals/{goal_id}/reopen` | member | 200 `GameStateModel` | Make an ended goal open again. |
| POST | `/api/v1/runs/{run_id}/goals/{goal_id}/check` | member | 200 `{outcome, quote, counted, game_state}` | Ask the model again what the open quest has achieved. |
| POST | `/api/v1/runs/{run_id}/goals/{goal_id}/stages` | member | 200 `GameStateModel` | Replace all stages of an open goal. |
| POST | `/api/v1/runs/{run_id}/goals/{goal_id}/stages/{stage}/entries/{entry}/remove` | member | 200 `GameStateModel` | Remove one counted entry of an open goal. |
| POST | `/api/v1/runs/{run_id}/main-quest/proposals` | member | 200 `{title, description, stages}` | Ask the model for a new main quest; nothing is stored. |
| POST | `/api/v1/runs/{run_id}/main-quest` | member | 200 `GameStateModel` | Start a new main quest as a new revision without a turn. |
| POST | `/api/v1/runs/{run_id}/turns` | member | 202 `{input_id, status}` | Store the player input (or none) as `pending` and play its turn in the background. |
| POST | `/api/v1/runs/{run_id}/inputs/{input_id}/replay` | member | 202 `{input_id, status}` | Rewind to before the input and re-narrate it (unchanged or edited) in the background. |
| GET | `/api/v1/runs/{run_id}/inputs/{input_id}` | member | 200 `PlayerInputModel` | Status of a stored input; the turn result once it is `done`. |
| GET | `/api/v1/scene-images/capabilities` | user | 200 | Scene-image feature flag and turn window. Always 200. |
| POST | `/api/v1/runs/{run_id}/scene-images` | member | 202 `SceneImageModel` | Start an asynchronous scene image for a turn (optional body `{turn_sequence}`, default the latest; 404 `not_found` for an unknown turn). |
| GET | `/api/v1/runs/{run_id}/scene-images` | member | 200 `{images: SceneImageModel[]}` | List images of the run, newest first. |
| GET | `/api/v1/runs/{run_id}/scene-images/{image_id}` | member | 200 `SceneImageModel` | One image (status, prompts, options). |
| GET | `/api/v1/runs/{run_id}/scene-images/{image_id}/content` | member | 200 bytes | Image bytes with the stored content type; only for `ready` images, otherwise 404. |
| DELETE | `/api/v1/runs/{run_id}/scene-images/{image_id}` | member | 204 | Move the image to the trash (archive, reversible; the bytes and prompts stay). 404 `not_found` for an unknown, foreign or already archived image; 409 `scene_image_in_progress` while it is still being generated. |
| GET | `/api/v1/settings/world-tracking` | user | 200 `{enabled}` | Whether world tracking is on. |
| GET / PUT | `/api/v1/admin/settings/world-tracking` | admin | 200 `{enabled, updated_at, updated_by}` | Read / switch world tracking for all games. PUT body `{enabled: bool}`. |
| GET / PUT | `/api/v1/admin/settings/story-summary` | admin | 200 `{interval, updated_at, updated_by}` | Read / change after how many turns the story is summarized, for all games, from the next turn. PUT body `{interval: int}`; 1 to 20, otherwise 422 `story_summary_invalid_interval`. Never saved: the value of `app.toml`, `updated_*` null. |
| GET / PUT | `/api/v1/admin/settings/turn-schedule` | admin | 200 `{max_parallel_calls, summary_alongside_extraction, updated_at, updated_by}` | Read / change which model calls of a turn overlap after the narration, for all games from the next turn. PUT body `{max_parallel_calls: int, summary_alongside_extraction: bool}`; `max_parallel_calls` 1 to 4, otherwise 422 `turn_schedule_invalid_max_parallel_calls`. Never saved: 3, `true`. |
| GET | `/api/v1/settings/scene-image-automation` | user | 200 `{enabled, every_turns}` | The rule for automatic scene images. The backend only stores it; the play screen applies it and requests a due image through the normal scene-image `POST`. |
| GET / PUT | `/api/v1/admin/settings/scene-image-automation` | admin | 200 `{enabled, every_turns, updated_at, updated_by}` | Read / change the rule for all games. PUT body `{enabled: bool, every_turns: int}`; `every_turns` 1 to 50, otherwise 422 `scene_image_automation_invalid_every_turns`. Never saved: `enabled` false, `every_turns` 5. |
| GET / PUT / POST | `/api/v1/admin/prompts`, `…/history`, `…/reset`, `…/options`, `…/options/**` | admin | see [Admin: prompts](#admin-prompts) | Manage system prompts and prompt options. |
| GET / PUT / POST | `/api/v1/admin/models`, `…/all`, `…/history`, `…/reset` | admin | see [Admin: models](#admin-models) | Manage the model choice per task. |
| GET / PUT | `/api/v1/admin/prompt-sets` | admin | see [Admin: prompt sets](#admin-prompt-sets) | List and switch the active prompt set (test feature). |
| GET / POST / PUT | `/api/v1/admin/image/catalog`, `…/catalog/import`, `…/setting`, `…/setting/history`, `…/accounts`, `…/accounts/active` | admin | see [Admin: image](#admin-image) | Image catalog, the image-generation setting, and the account that renders new images. |
| POST | `/api/v1/diagnostics/frontend-errors` | user | 204 | Report a frontend tooling error. |

"member" means: valid session and the caller `(issuer, subject)` is a member of the run (checked by the application operation behind the endpoint, not by the router; otherwise 403 `not_a_run_member`). `GET /api/v1/runs` filters by `(issuer, subject)` directly. Exception: the scene-image `GET` and `DELETE` endpoints answer a non-member and an unknown run like a run without images (empty list, else 404 `not_found`), never 403.

### Run lifecycle

```text
POST /runs/proposals  ->  proposal (transient, 30 min)
POST /runs            ->  draft run, revision 1
POST /runs/{id}/playthroughs -> active run, revision 1
POST /runs/{id}/turns ->  202 input_id; the turn runs in the background (revision +1 when done)
POST /runs/{id}/inputs/{input_id}/replay -> 202 input_id (same id when unchanged, new id when edited); rewound, runs in the background
GET /runs/{id}/inputs/{input_id} -> pending | done (with result) | failed (with error)
PATCH /runs/{id}/configuration -> revision +1 without a turn
```

#### `POST /api/v1/runs/proposals`

Request (`ProposeRunRequestModel`):

| Field | Type | Rule |
|---|---|---|
| `initial_prompt` | string | min length 1 |
| `control_mode` | `"player"` \| `"director"` | required |
| `controllable_characters` | `[{name, description="", profile={}}]`; `profile` has the six optional fields of a character (`gender` is `male`, `female`, `diverse` or `""`; the others are texts of at most 300 characters), and what it fills wins over the extraction (`player` mode) | `player` mode: 0 or 1 entry (without one the player is chosen at confirmation); `director` mode: 0..n. Names unique (case-insensitive). |
| `language` | string, optional | default `de` |
| `prompt_profile` | object, optional | see below; omitted means the server default profile |
| `quests_enabled` | boolean, optional | default `true`; whether the run has a main quest |

`prompt_profile` (`EditablePromptProfileModel`) contains ten required keys plus the optional `tone`; there is no `control_mode` key (it is the top-level field):

```json
{
  "genre": "dark_fantasy",
  "tone": "dark",
  "prose_style": "balanced",
  "perspective": "third_person_limited",
  "pacing": "balanced",
  "length": "standard",
  "player_agency": "strict",
  "consequence": "balanced",
  "challenge": "balanced",
  "content_profile": "teen"
}
```

Omitting `tone` (or sending no profile at all) selects no tone: no tone text is rendered into the prompt. Option ids are validated against the prompt package before any model call (422 `invalid_prompt_selection`). `narrative_boundaries`, prompt package id and version are server-determined (`api/default_configuration.py`). Combination rules (`first_person`/`second_person` are invalid with `director`; `player` needs exactly one seed) are in [domain-model.md](./domain-model.md#prompt-profile).

Response (`RunProposalModel`): `proposal_id`, `continuation {narration, options[]}`, `world` (`WorldStateModel`), `suggested_player_entity_ids` (display hint only), `suggested_title`, `main_quest` (`{title, description, stages: [{text, target}]}` with one to three stages, or `null`: quests disabled or the model gave none). Every proposed character is a neutral entity; nobody is player-controlled yet. `continuation.options` are non-binding suggestions; they are stored with the run when the proposal is confirmed (and copied to a playthrough forked from it).

#### `POST /api/v1/runs`

Request (`ConfirmRunProposalRequestModel`): `proposal_id`, optional `run_name` (blank/omitted falls back to `suggested_title`), `character_decisions: [{entity_id, role: "player"|"npc", removed=false, description=null, profile=null}]`, `item_decisions: [{entity_id, removed=false}]`, `main_quest: {title?, description?, stages?: [{text, target}]} | null` (`title` at most 120, `description` at most 1000, a stage `text` at most 200 characters; a missing or `null` text keeps the proposed one; `stages` is a complete list and, when missing or `null`, the proposed ones stay).

- Creates a `draft` `GameRun` at revision 1; the caller becomes `owner`. Characters decided as `player` become the member's controlled entities (`player` mode requires exactly one).
- Removing an entity also drops its links and facts.
- A proposed main quest becomes one open `main` goal without `started_at`, owned by every character decided as `player` (in `director` mode possibly none). The goal gets the stages, nothing counted. Without a proposed quest there is no goal. A change without a proposed quest, a blank text, or a list of stages that is not one to three with a text and a `target` from 1 to 5 is 422 like other invalid input.
- `description` (at most 2000 characters) and `profile` of a decision replace the proposed texts as a whole, only for a `character` (422 otherwise); `null` or missing keeps them. This is no user edit during the game (`edited_by_user` stays false).
- A proposal can be confirmed only by the identity that created it, once. Unknown, expired and foreign proposals all give the same 404 `not_found`.

#### `POST /api/v1/runs/{run_id}/playthroughs`

No body. Source must be `draft` (otherwise 409 `playthrough_source_not_draft`); the caller must be a member of the source (otherwise 403 `not_a_run_member`). The source run stays unchanged and can be forked any number of times.

#### `POST /api/v1/runs/{run_id}/turns`

Request: `{player_input: string | null}`. The field is required; `null` lets the story continue without an input, a missing, empty or blank value is 422. Answers **202** `{input_id, status: "pending"}` as soon as the input is stored; the turn runs in a background thread ([persistence.md](./persistence.md#schema), table `player_inputs`). Checked synchronously: membership (403 `not_a_run_member`), run `active` (409 `run_not_active`), and no other input of the run `pending` (409 `turn_in_progress`). A `failed` input of the run is archived and replaced by the new one. A turn is never run inside the request, so proxy and browser timeouts do not affect it.

#### `POST /api/v1/runs/{run_id}/inputs/{input_id}/replay`

"Ab hier neu erzählen". Request: `{player_input: string | null}` (the field may also be missing). `null`, missing, blank or a text equal to the stored one (after trimming): the same input becomes `pending` again, no new row, the answer carries the **same** `input_id`. Another text: the old input stays `archived` and a new `pending` input takes its place, the answer carries the **new** `input_id`. Answers **202** `{input_id, status: "pending"}`; the client then polls `GET …/inputs/{input_id}` with that id and reloads the run (later turns are archived, the revision grew by one). For an answered input (`done`) the run is first rewound to the state before it; a `failed` input has no turn, so nothing is rewound. Rewind and input change are one database transaction; the background turn starts after the commit. Errors, all synchronous: 403 `not_a_run_member`, 404 `input_not_found` (unknown, foreign or `archived` input; unknown run is 404 `not_found`), 409 `run_not_active`, 409 `rewind_multiplayer` (the run has more than one member), 409 `turn_in_progress` (an input of the run is `pending`), 409 `revision_conflict` (the run changed meanwhile; reload and retry).

#### `GET /api/v1/runs/{run_id}/inputs/{input_id}`

Response `PlayerInputModel`: `input_id`, `text` (`string | null`, `null` for a turn without input), `status` (`pending` | `done` | `failed` | `archived`), `error` (`{kind, message, timeout_seconds}` | `null`), `created_at`, `result` (`TurnResultModel` | `null`). Unknown input or run: 404 `not_found`; not a member: 403 `not_a_run_member`. Clients poll until `status` is `done` or `failed`.

- `done`: `result` has `state` (`GameStateModel`, current), `continuation {narration, options[]}`, `proposed_change_count`, `summary_failed`, `summary_failure_message`. `proposed_change_count` and the summary failure are transient and held in the memory of the backend process; after a restart they are zero/`null` while the turn is still `done`. `continuation.options` of the input result are read from the same memory; the stored set that survives a restart is `GameDocument.continuation_options`.
- `failed`: `error.kind` is a `StoryTurnErrorKind` value (`invalid_configuration`, `model_failure`, `model_timeout`, `invalid_model_response`, `invalid_candidate_reference`, `domain_rejection`, `unknown_member`, `run_not_active`) or `interrupted` (backend restarted while pending) or `internal_error`. `timeout_seconds` is set only for `model_timeout` (the configured limit of the provider call). A failed turn leaves world, story and revision unchanged.
- `archived`: a `failed` input replaced by a newer submission; its error is dropped.

#### `PATCH /api/v1/runs/{run_id}/characters/{entity_id}`

Body `{base_revision, description, profile, name?, aliases?}`: `description` and `profile` are the complete new texts, not a patch; a missing text empties it. A missing `name` or `aliases` keeps what the character has; `aliases` replaces all of them, and the former name stays only when it is listed. Blanks, repeated names and the name itself drop out of `aliases`. `description` has at most 2000 characters, each of the six profile fields at most 300, a name or alias at most 100, `aliases` at most 30 entries. A new name is settled: no turn changes it again (`name_settled`). The character is marked `edited_by_user`; its name, aliases, description and profile then survive a replay. Errors: 409 `revision_conflict` (other revision), 409 `turn_in_progress` (an input is `pending`), 422 `domain_validation_failed` (unknown or inactive entity, not a character, a blank name).

#### `POST /api/v1/runs/{run_id}/goals/{goal_id}/abandon` and `…/reopen`

Body `{base_revision (≥1)}`; the answer is the new `GameStateModel`. `abandon` sets an open goal to `abandoned` with `ended_at` = the latest turn, at least 1. `reopen` sets an ended goal back to `open` without `ended_at`; a completed goal loses the entry counted last (highest turn, then the last stage). A main quest is not reopened while another one is open. Both are refused with `goal_not_found`, `revision_conflict`, `turn_in_progress`, `quests_disabled`, and with `goal_not_open` (abandon), `goal_not_ended` or `main_quest_already_open` (reopen).

#### `POST /api/v1/runs/{run_id}/goals/{goal_id}/check`

Body `{base_revision (≥1)}`. Answers `{outcome, quote, counted, game_state}`: `outcome` is `open`, `completed` or `failed`; `counted` lists what was newly counted as `{stage (position from 0), name, turn, quote}`, where `turn` is the turn whose narration holds the quote, else the latest one, and a stage MAY get several entries; `quote` is the sentence that shows a failure, for `completed` that of the last new entry, else `null`. `game_state` has a new revision when something was counted or the quest ended. A failure without a quote answers `open`. The model is asked inside the request, about the turns after `started_at` (without it all turns), at most the latest 20, and once again after a failure. Every refusal comes before the model call: `goal_not_found`, `revision_conflict`, `quests_disabled`, `goal_not_open`, `world_tracking_disabled`, `turn_in_progress`, `goal_nothing_to_check`. A state that changed during the call gives `revision_conflict` and nothing is stored; a model that fails twice gives 502 `story_model_unavailable`. No next quest is derived.

#### `POST /api/v1/runs/{run_id}/main-quest/proposals`

Body `{base_revision (≥1), rejected_titles?}`; `rejected_titles` holds at most 10 titles of earlier proposals (each 1 to 120 characters), which the model is told not to repeat. Answers `{title, description, stages: [{text, target}]}`; a text over 120, 1000 or 200 (stage) characters is cut after a word and ends with `…`. Nothing is stored. The model is asked inside the request and once again after a failure. Every refusal comes before the model call: `revision_conflict`, `quests_disabled`, `main_quest_already_open`, `world_tracking_disabled`, `turn_in_progress`; a model that fails twice gives 502 `story_model_unavailable`.

#### `POST /api/v1/runs/{run_id}/main-quest`

Body `{base_revision (≥1), title, description, stages: [{text, target}]}` (title 1 to 120 and description 1 to 1000 characters after trimming, a stage text at most 200, else 422; no or more than three stages, one without text or a target outside 1 to 5 give 422 `goal_stages_invalid`; none of them has a counted entry); the answer is the new `GameStateModel`. The new open `main` goal belongs to every active player character (none: to the story) and has `started_at` = the latest turn, none before the first one. The texts need not stem from a proposal. Refused with `revision_conflict`, `turn_in_progress`, `quests_disabled` and `main_quest_already_open`.

#### `POST …/goals/{goal_id}/stages` and `…/stages/{stage}/entries/{entry}/remove`

Both answer the new `GameStateModel` (a revision without a turn), for open goals only. `stages`: body `{base_revision (≥1), stages: [{text (at most 200 characters), target, keeps}]}` replaces all stages; `keeps` is the position of the former stage whose entries stay, else `null`. Refused with 422 `goal_stages_invalid` (not one to three, blank text, `target` not 1 to 5, `keeps` unknown or twice, more entries than `target`) and 409 `goal_stages_complete` (every stage would be full: the user cannot complete a quest). `remove`: body `{base_revision}`, positions from 0; 404 `goal_entry_not_found`. Both are also refused like `abandon` (`goal_not_found`, `revision_conflict`, `turn_in_progress`, `quests_disabled`, `goal_not_open`).

#### `PATCH /api/v1/runs/{run_id}/configuration`

Request: `{base_revision (≥1), language, prompt_profile, quests_enabled?}`; the profile is complete, not a partial patch. A missing or `null` `quests_enabled` keeps the run's value; stored goals stay either way. The server keeps the run's current `control_mode`, `narrative_boundaries`, prompt package id and version; they cannot be changed here. Validates membership, base revision and option ids; returns the new `GameStateModel`.

### Transport documents

`GameDocument = {schema_version: 1, game_run, game_state, open_input, continuation_options}`. `continuation_options` (`list[str]`, empty when none) are the run's latest suggested next moves, stored beside the game state and replaced by every committed turn; a rewind ("Ab hier neu erzählen") empties them. Only `GET /runs/{run_id}` fills them; confirm and playthrough responses carry `[]`. `open_input` (`PlayerInputModel` without `result`, or `null`) is the run's latest `pending` or `failed` input; a client shows it after a reload and keeps polling when it is `pending`.

- `game_run` (`GameRunModel`): `id`, `name`, `status`, `current_revision`, `members[{issuer, subject, game_role, controlled_entity_ids[]}]`, `created_at`, `updated_at`.
- `game_state` (`GameStateModel`): `run_id`, `revision`, `configuration` (language, full prompt profile, `narrative_boundaries`, `prompt_package_id`, `prompt_package_version`, `quests_enabled`), `world` (`entities`, `links`, `facts`, `knowledge`, `rules`, `goals` (each with `stages: [{text, target, entries: [{name, counted_at}]}]`), `scene_location_ids`), `story` (`turns`, `summaries`, `current_turn_sequence`, optional `initialization`). Each turn in `story.turns` has `id`, `sequence`, `player_input` (`string | null`), `narration`, `based_on_revision`, `resulting_revision`, `completed_at` and `input_id` (the stored input it answers). Each fact in `world.facts` has `subject_id` and `inactive_at` (both nullable) and `lifetime` (`permanent`, default, or `scene`; see [domain-model.md](./domain-model.md)). Each entity in `world.entities` has `profile` (`age`, `appearance`, `background`, `traits`, `abilities`, each a string of at most 300 characters, `gender` with `male`, `female` or `diverse`, all with `""` = unknown, `edited_by_user` and `name_settled`); it is `null` for every kind but `character`. Each goal in `world.goals` has `id`, `kind` (`main`|`side`), `title`, `description`, `status` (`open`|`completed`|`failed`|`abandoned`), `owner_entity_ids` (player characters, empty: the story), `started_at` (`int` or `null`: from the opening) and `ended_at` (`int`, set exactly while not `open`).
- `schema_version` increases only on breaking changes (removed or renamed field, changed type or meaning). Adding a field with a default is additive.
- Semantics of the contained fields: [domain-model.md](./domain-model.md).

`RunSummaryModel`: `id`, `name`, `status`, `current_revision`, `game_role`, `updated_at` (no world snapshot).

### Prompt catalog

`GET /api/v1/prompt-profile` returns `{package_id, package_version, categories[{id, default_option_id, options[{id, description}]}]}`. Categories: `genre`, `tone`, `prose_style`, `perspective`, `pacing`, `length`, `control_mode`, `player_agency`, `consequence`, `challenge`, `extraction`, `content_profile`. `control_mode` and `extraction` are listed for UI construction but are not keys of the editable `prompt_profile`: `control_mode` is a top-level field of the proposal request, `extraction` is not part of the stored configuration. The catalog default of `tone` is `balanced`, but an unset tone is stored as `null` and is not that option.

### Scene images

A switchable feature (`[scene_image]` in `Backend/configs/app.toml`).

- `GET /api/v1/scene-images/capabilities` (always 200): `enabled`, `turn_window`. When disabled: `enabled: false`, `turn_window: null`. Players do not choose model, LoRAs or refinement; the admin setting decides (see "Admin: image"). When disabled, all other scene-image endpoints answer 409 `scene_image_disabled`.
- `POST /api/v1/runs/{run_id}/scene-images`: optional body `{"turn_sequence": n}` (`0` = the opening); without it the image is for the latest turn. For an earlier turn the prompt window ends at that turn and the world comes from the revision that turn resulted in (the opening: the revision before the first turn); an unknown or archived turn answers 404 `not_found`. All other body fields are ignored. The generation plan (model, LoRAs, refinement, negative prompts) is resolved from the active admin setting and the catalog and stored on the image. Responds immediately with 202 and a `pending` image; rendering runs as a background task. Poll `GET …/{image_id}` or the list until `status` is `ready` or `failed` (`error_message` is set on failure). No automatic retry; a new POST starts a new generation.
- `SceneImageModel`: `image_id`, `run_id`, `turn_sequence`, `status` (`pending`|`ready`|`failed`), `model`, `prompt_style` (`tags`|`sentences`), `loras[{file, weight}]`, `refine`, `refine_model`, `refine_strength`, `width`, `height`, `seed`, `prompt`, `compact_prompt`, `error_message`, `created_at`, `completed_at`.
- An image belongs to the latest turn at request time (`turn_sequence`; `0` = opening only). A run without opening and turn gives 422 `scene_image_no_story`.
- If a `pending` image for the same turn exists and is younger than the configured active window, the POST returns it instead of starting a second paid generation; older pending images count as orphaned and do not block.
- Images are not part of `GameState`; there is no revision check.
- `DELETE …/{image_id}` only archives (`archived_at`); every list and read then answers as for a missing image. Restoring, a trash view and purging are a later task (the lifecycle is `active → archived → purged`, architecture rule 10).
- `…/content` requires the session. The frontend fetches the bytes and uses an object URL, so failures arrive as typed errors.

### Admin (role `admin`)

The role comes from the session, which took it from the provider at login; a session of the app has no roles. 401 without a session, 403 `forbidden` without the role. `created_by` is the username, falling back to the subject.

#### Admin: prompts

Package is fixed to `story.base`/`1`. Changes take effect on the next story request.

| Call | Body / query | Result |
|---|---|---|
| `GET /api/v1/admin/prompts` | – | `{package_id, package_version, entries[]}` |
| `GET /api/v1/admin/prompts/history` | `?kind=&key=` | `{versions[]}`, newest first; 404 for an unknown entry |
| `PUT /api/v1/admin/prompts` | `{kind, key, text}` | New active version; unchanged text creates nothing. Empty text or more than 20000 characters: 422 `invalid_prompt_text`; unknown entry: 404 |
| `POST /api/v1/admin/prompts/reset` | `{kind?, key?}` | `{kind, key}` resets one entry, `{kind}` all of that kind, `{}` all; each deviating entry gets a new `toml_reset` version. `key` without `kind`: 422 |
| `POST /api/v1/admin/prompts/options` | `{category, option_id, text}` | 201, new custom option. Only categories `genre`, `tone`, `prose_style`; `option_id` matches `^[a-z][a-z0-9_]{1,39}$`. Errors: 422 `invalid_prompt_option`, 422 `invalid_prompt_text`, 409 `prompt_option_exists` (also for ids in the trash). Never becomes a default option. |
| `DELETE /api/v1/admin/prompts/options` | `?category=&option_id=` | 204, archive. 409 `prompt_option_not_removable` (shipped option), 409 `prompt_option_in_use` (selected by a stored game configuration), 404 unknown |
| `GET /api/v1/admin/prompts/options/archived` | – | `{versions[]}` (newest version per option) |
| `POST /api/v1/admin/prompts/options/restore` | `{category, option_id}` | 204; 404 if not archived/unknown |
| `DELETE /api/v1/admin/prompts/options/archived` | `?category=&option_id=` | 204, purge including history. 409 `prompt_option_not_archived` for an active option, 404 unknown |
| `POST /api/v1/admin/prompts/options/removal` | `{mode: "archive"\|"purge", options?: [{category, option_id}]}` | `{outcomes: [{key, status, message}]}`; `status` is `done`, `in_use`, `protected`, `not_archived` or `not_found`. Without `options`, `archive` targets all custom options and `purge` everything in the trash. One blocked option does not stop the others; not one transaction; safe to repeat. |

Entry fields: `version_id`, `kind` (`task`|`option`|`directive`), `key` (task or directive id; `<category>/<option>` for options), `text`, `is_default`, `task_ids`, `source` (`toml_seed`|`ui`|`toml_reset`), `created_at`, `created_by`, `is_active`, `is_modified` (active version is a UI edit), `is_custom` (option created in the UI, no TOML original).

#### Admin: models

Tasks: `story`, `extraction`, `summary`, `scene_image`. A change applies from the next model call without restart.

| Call | Body / query | Result |
|---|---|---|
| `GET /api/v1/admin/models` | – | `{settings[], candidates[]}`. `settings`: active version per task. `candidates`: models from `configs/llm.toml` per task (`task`, `model_ref`, `provider_id`, `model_id`). |
| `GET /api/v1/admin/models/history` | `?task=` | `{versions[]}`, newest first |
| `PUT /api/v1/admin/models` | `{task, model_ref, temperature?, max_output_tokens?}` | New active version; unchanged values create nothing. Model not a candidate of the task: 422 `invalid_model_selection`. Temperature must be finite and in 0..2, tokens > 0: else 422 `invalid_generation_options`. Missing options mean provider default. |
| `PUT /api/v1/admin/models/all` | `{provider_id, model_id}` | `{versions[]}`: the new active versions. One write for all tasks; each keeps its options, tasks already using the model are skipped. Model not a candidate of every task: 422 `invalid_model_selection`, nothing changes. |
| `POST /api/v1/admin/models/reset` | `{task?}` | Re-applies the `llm.toml` defaults for one or all deviating tasks as `toml_reset` versions. |

### Admin: prompt sets

A *set* is one prompt text of a package version (`Backend/prompts/<package>/sets/<label>.toml`, same structure as `<version>.toml`; it may leave out the task `world_tidy`). The admin picks one set that applies to every game, also running ones; the original text of the version is the set `default`. Test feature, built to be removed.

| Request | Body | Response |
|---|---|---|
| `GET /api/v1/admin/prompt-sets` | – | `{active, sets[]}`; each set `{label, is_active}`, `default` first. |
| `PUT /api/v1/admin/prompt-sets` | `{label}` | The same overview with the new `active`. Unknown label: 404 `not_found`. |

`/api/v1/admin/prompts` (view, edit, reset) works on the active set. A set overlays the default: an entry it lacks (for example an option added by hand) shows the default's. Text edits go to the active set; new options and archive, restore, purge of options act on the default, so every set shares the option list.

Setting fields: `version_id`, `task`, `model_ref`, `temperature`, `max_output_tokens`, `source`, `created_at`, `created_by`, `is_active`, `is_modified`. Providers, URLs, secrets and the model catalog stay in `configs/llm.toml` / `configs/llm.secrets.toml` and are not editable through the API.

#### Admin: image

The image catalog (models and LoRAs) comes from a local file the admin uploads; the setting says which model, LoRAs and refinement every scene image uses. Without a saved setting the defaults of `app.toml` apply. Without the operations (not configured) every call answers 503.

| Call | Body / query | Result |
|---|---|---|
| `GET /api/v1/admin/image/catalog` | – | `{models[], loras[]}` (all stored fields; models by `key`, LoRAs by `kind`, `group`, `label`) |
| `POST /api/v1/admin/image/catalog/import` | `{toml}` (1 to 1,048,576 characters) | `{models_added, models_updated, loras_added, loras_updated, skipped[{kind, key, reason}]}`; invalid file: 422 `invalid_image_catalog`. Repeating it is safe; entries missing from the file stay. |
| `GET /api/v1/admin/image/setting` | – | `{setting}`: the active version or `null` |
| `PUT /api/v1/admin/image/setting` | `{model_key, loras[{file, weight}], max_loras, refine_enabled, refine_model_key?, refine_strength, negative_prompt?, refine_negative_prompt?}` | New active version. A rule violation is a 422 with the error `image_setting_<kind>` (`unknown_model`, `unknown_lora`, `lora_not_compatible`, `weight_out_of_range`, `duplicate_lora`, `too_many_loras`, `invalid_max_loras`, `invalid_refine`, `invalid_value`); the first violation is reported. |
| `GET /api/v1/admin/image/setting/history` | – | `{versions[]}`, newest first |
| `GET /api/v1/admin/image/accounts` | – | `{accounts[{account_id, label, editable, readable}], active_account_id, updated_at, updated_by, can_edit}`: the accounts of the server's file and the entered ones (`editable`; `readable: false` when its stored data cannot be decrypted; `can_edit: false` without `[encryption] key` in `scene_image.secrets.toml`) and the one that renders new images. Never saved: the first account, `updated_at` and `updated_by` null. No account configured: `[]` and `null`. |
| `PUT /api/v1/admin/image/accounts/active` | `{account_id}` | Same shape. Applies to all games from the next image; an account that is not configured: 422 `image_account_unknown`. |
| `POST /api/v1/admin/image/accounts` | `{label, url, key, secret}` | 201 `{account_id, accounts, check}` (`accounts` as above, `check` is `valid`, `rejected` or `unreachable`); the account is stored whatever the check says. 422 `image_account_invalid`, 409 `image_account_key_missing`. |
| `PUT /api/v1/admin/image/accounts/{account_id}` | Same; empty or missing `url`, `key`, `secret` keep the stored value, a new `url` needs both `key` and `secret` | 200, same shape. An account of the file or an unknown one: 422 `image_account_unknown`. |
| `POST /api/v1/admin/image/accounts/{account_id}/check` | – | `{status}`. May make the provider start the image service. |

Accounts come from `configs/scene_image.secrets.toml`, read per call, and from the table `image_accounts`, encrypted. No response carries their address or token. `active_account_id` can name an account missing from `accounts` (removed from the file after it was selected): scene-image requests then fail with 500 `scene_image_configuration_invalid` until another one is selected; no other account is used in its place. With scene images switched off both account calls answer 409 `scene_image_disabled`. The account is not part of the player's `SceneImageModel`.

### Frontend diagnostics

`POST /api/v1/diagnostics/frontend-errors` (204) records non-401 frontend tooling errors (network, JSON parse, synchronous tooling errors). Field limits: `source` ≤ 100, `message` ≤ 2000, `url` ≤ 500, `user_agent` ≤ 300; violations give 400 `invalid_frontend_error_report`. 401 responses are not reported through this endpoint.

### Authentication and configuration

The backend signs the user in at the identity provider (OpenID Connect, authorization code with PKCE) and keeps the session; the browser never sees a token.

- `GET /api/v1/auth/login` stores a login attempt (10 minutes, usable once), sets the short-lived cookie `story_game_login` and redirects to the provider. `return_to` must be a path inside the frontend; anything else becomes `/`.
- `GET /api/v1/auth/callback` accepts the answer only from the browser that started the login, exchanges the code, checks the ID token, sets `story_game_session` and redirects to `return_to` with `signed_in=1` added. If the frontend then finds no session, the browser withholds the cookie; it must not start another login. Every failure redirects to `/?login_error=1` (a login of the app: `io.github.ukf-hoppmann.storygame://login?error=1`); the reason is only in the log (`login_failed`).
- `POST /api/v1/auth/logout` deletes the session, which signs out every tab, and returns the page the browser must open next so that the provider ends its session too.
- A browser session ends after `STORY_GAME_SESSION_IDLE_MINUTES` without use and at the latest after `STORY_GAME_SESSION_MAX_HOURS`. Roles are fixed at login: a role taken away works from the next login on.
- Cookies are `HttpOnly`, `SameSite=Lax`, without `Domain`, and `Secure` when `STORY_GAME_PUBLIC_URL` is `https`. Page and API should share one address; two hosts work only if the browser counts them as one site, which WebKit may not do for `*.localhost`.

#### App login

1. The app creates a secret `verifier` and opens `GET /api/v1/auth/login?app_challenge=<BASE64URL(SHA-256(verifier))>` in a browser window (no `=`, exactly 43 characters; anything else is 422).
2. The backend signs in at the provider as for the website, but with `prompt=login`, so the credentials are always asked for. It also sets the cookie `story_game_login_app` (like `story_game_login`), so that a failure leads back into the app even without a valid attempt. A login without `app_challenge` removes it.
3. The callback creates **no** session and no session cookie, only a handover, and answers 303 to `io.github.ukf-hoppmann.storygame://login?code=<one-time code>` (a hyphen instead of the app id's underscore, which a URL scheme does not allow).
4. `POST /api/v1/auth/app/session` with `{code, verifier}` (each 1 to 200 characters) answers 200 `{session_token}` with `Cache-Control: no-store`. The code is valid for 2 minutes and once; an attempt with a wrong `verifier` uses it up too. Unknown, used, expired and wrong secret all give the same 401 `unauthorized`; the reason is only in the log (`login_failed`). An unreadable store is 503 `persistence_unavailable`.
5. The app sends `Authorization: Bearer <session_token>`.

A session of the app ends `STORY_GAME_APP_SESSION_IDLE_DAYS` after its last use and has no maximum age. It carries no roles: admin endpoints answer 403, `GET /api/v1/session` says `is_admin: false`. `POST /api/v1/auth/logout` with the header ends it and leaves any cookie alone; the app does not open the returned `logout_url`.

`get_current_initiator` (`api/dependencies.py`) looks the session up and derives `RunInitiator(issuer, subject)`; `require_admin` additionally requires the role `admin`. What differs between providers (addresses, role and name claims) is an `OidcProviderProfile` in `infrastructure/auth/profiles.py`; the checks (RS256 signature, issuer, client, expiry, nonce, subject) are the same for all. `keycloak` reads roles from `realm_access.roles` and the name from `preferred_username`; `auth0` reads roles from `https://story-game/roles` and the name from `nickname`. Compose passes provider, issuer, internal URL, client id and secret through from the outside, with Keycloak as default.

| Environment variable (`api/config.py`) | Default / meaning |
|---|---|
| `STORY_GAME_AUTH_PROVIDER` | `keycloak`; name of the provider profile (`keycloak` or `auth0`), an unknown one stops the start |
| `STORY_GAME_AUTH_ISSUER` | `http://localhost:8082/realms/story-game`; trusted issuer as the browser reaches it (Compose uses `http://auth.storygame.localhost/realms/story-game`); it must equal the token's `iss`, so for Auth0 it must end with `/` |
| `STORY_GAME_AUTH_INTERNAL_URL` | optional; the issuer's address for calls of the backend (Compose sets the in-network Keycloak URL; for Auth0 set it to empty) |
| `STORY_GAME_AUTH_CLIENT_ID` | `story-game-backend` |
| `STORY_GAME_AUTH_CLIENT_SECRET` | required |
| `STORY_GAME_PUBLIC_URL` | `http://localhost:8000`; the backend's address in the browser |
| `STORY_GAME_FRONTEND_URL` | `http://localhost:5173`; target after login and logout |
| `STORY_GAME_SESSION_IDLE_MINUTES`, `STORY_GAME_SESSION_MAX_HOURS` | `720`, `168` |
| `STORY_GAME_APP_SESSION_IDLE_DAYS` | `90` |
| `STORY_GAME_POSTGRES_DSN` | `postgresql://story_game:story_game_dev@localhost:5433/story_game` |
| `STORY_GAME_AUTO_MIGRATE` | default `true`; apply SQL migrations at startup |
| `STORY_GAME_PROMPT_ROOT` | `prompts`; TOML prompt packages; at every start they fill in and renew never-edited prompts |
| `STORY_GAME_CONFIG_PATH` | `configs/app.toml` |
| `STORY_GAME_LLM_CONFIG_PATH` | `configs/llm.toml` |
| `STORY_GAME_CORS_ALLOWED_ORIGINS` | comma-separated; default `http://localhost:5173`; Compose sets `http://storygame.localhost` |
| `STORY_GAME_API_TITLE`, `STORY_GAME_API_VERSION`, `STORY_GAME_DEV_ISSUER`, `STORY_GAME_DEV_SUBJECT` | development/test only |

## Behavior

### Error envelope

Every handled error has the form `{"error": <code>, "detail": <text>, ...}` (`api/errors.py`). `detail` is German text intended for display; callers must branch on `error` and the HTTP status. Request-body and path validation errors raised by FastAPI itself return 422 with FastAPI's default `{"detail": [...]}` shape, not this envelope.

| HTTP | `error` | Cause |
|---|---|---|
| 400 | `invalid_frontend_error_report` | Report violates the field limits |
| 401 | `unauthorized` | No session, or it ended or expired |
| 403 | `forbidden` | Admin endpoint without the role `admin`, or a writing request without an allowed `Origin` |
| 403 | `not_a_run_member` | Caller is not a member of the run |
| 404 | `not_found` | Unknown run, revision, proposal (also expired or foreign), image, prompt entry, model setting |
| 409 | `revision_conflict` | Base revision is stale (also domain `RevisionConflictError`) |
| 409 | `run_not_active` | Turn against a `draft` run |
| 409 | `turn_in_progress` | The run already has a `pending` input |
| 409 | `rewind_multiplayer` | Replay in a run with more than one member |
| 404 | `input_not_found` | Replay of an unknown, foreign or archived input |
| 404 | `goal_not_found` | The run has no goal with this id |
| 404 | `goal_entry_not_found` | No counted entry at these positions |
| 422 | `goal_stages_invalid` | The stages of a goal are not possible |
| 409 | `goal_stages_complete` | The change would complete the goal |
| 409 | `quests_disabled`, `goal_not_open`, `goal_not_ended`, `main_quest_already_open`, `world_tracking_disabled`, `goal_nothing_to_check` | A goal or main-quest action the state of the run does not allow |
| 409 | `playthrough_source_not_draft` | Fork from a run that is not `draft` |
| 409 | `scene_image_disabled` | Scene images switched off |
| 409 | `scene_image_in_progress` | Archiving a scene image that is still being generated (a pending image older than the active window counts as abandoned and may be archived) |
| 409 | `prompt_option_exists`, `prompt_option_not_removable`, `prompt_option_not_archived`, `prompt_option_in_use` | Prompt option lifecycle conflicts |
| 422 | `domain_validation_failed` | Domain or state rejection |
| 422 | `invalid_prompt_selection` | Option id unknown for its category (extra keys `category`, `option_id`) |
| 422 | `invalid_prompt_package_reference` | Referenced prompt package does not exist |
| 422 | `invalid_player_character_seed` | Excess or duplicate controllable-character seed |
| 422 | `scene_image_no_story`, `scene_image_invalid_options` | Scene-image request not satisfiable |
| 422 | `scene_image_automation_invalid_every_turns` | Turn count of the automation rule outside 1 to 50 |
| 422 | `image_account_unknown` | Selected image account is not configured on the server |
| 422 | `turn_schedule_invalid_max_parallel_calls` | Number of simultaneous calls outside 1 to 4 |
| 422 | `invalid_prompt_text`, `invalid_prompt_option`, `invalid_model_selection`, `invalid_generation_options` | Admin input rejected |
| 500 | `story_configuration_invalid` | Server-side configuration for story generation is invalid |
| 500 | `story_initialization_inconsistent`, `story_turn_inconsistent` | Model output passed parsing but is internally inconsistent |
| 500 | `prompt_package_configuration_invalid`, `scene_image_configuration_invalid`, `image_accounts_unreadable`, `prompt_source_unavailable`, `model_catalog_unavailable`, `persistence_consistency_failed` | Server-side configuration or stored-data problem |
| 502 | `story_model_unavailable` | Model unreachable or unusable output |
| 502 | `scene_image_failed` | Prompt or render step failed |
| 503 | `persistence_unavailable` | Store unreachable (also for session, prompt, model-setting, world-tracking, story-summary, turn-schedule, scene-image-automation and image-account stores) |
| any | `http_error` | Other `HTTPException` |

### Initialization failures (proposal creation)

The application returns an initialization error with a `kind` and a `stage` (`story_generation` or `world_extraction`, defined in `application/initialization_errors.py`). The stage is for diagnostics only and is not exposed in HTTP.

| Kind | Meaning | HTTP | `error` |
|---|---|---|---|
| `invalid_configuration` | Invalid control mode, or `first_person`/`second_person` with `director` | 500 | `story_configuration_invalid` |
| `missing_player_character` | `player` mode with more than one controllable-character seed | 422 | `invalid_player_character_seed` |
| `duplicate_controllable_character` | Two seeds with the same name (case-insensitive) | 422 | `invalid_player_character_seed` |
| `model_failure` | Model call failed (unreachable, timeout, authentication, …) | 502 | `story_model_unavailable` |
| `invalid_model_response` | Model answered with unusable or unparsable output | 502 | `story_model_unavailable` |
| `invalid_candidate_reference` | Extraction refers to a local candidate reference that does not exist | 500 | `story_initialization_inconsistent` |
| `domain_rejection` | The domain rejected the extracted world | 422 | `domain_validation_failed` |

### Turn failures

The turn runs in the background, so these failures reach the client as `error.kind` of the polled input, not as an HTTP status. The table gives the status each error maps to; only `run_not_active`, `unknown_member` (`not_a_run_member`) and `turn_in_progress` are answered synchronously by `POST …/turns`.

| Kind / error | HTTP | `error` |
|---|---|---|
| `invalid_configuration` | 500 | `story_configuration_invalid` |
| `model_failure`, `model_timeout`, `invalid_model_response` | 502 | `story_model_unavailable` |
| `invalid_candidate_reference` | 500 | `story_turn_inconsistent` |
| `domain_rejection` | 422 | `domain_validation_failed` |
| `unknown_member` | 403 | `not_a_run_member` |
| `run_not_active` | 409 | `run_not_active` |
| context selection error | 500 | `story_turn_inconsistent` |

### Scene-image failures

| Kind | HTTP | `error` |
|---|---|---|
| `disabled` | 409 | `scene_image_disabled` |
| `no_story` | 422 | `scene_image_no_story` |
| `not_found` | 404 | `not_found` |
| `in_progress` | 409 | `scene_image_in_progress` |
| `invalid_options` | 422 | `scene_image_invalid_options` |
| `access_denied` | 403 | `not_a_run_member` |
| `store_unavailable` | 503 | `persistence_unavailable` |
| `prompt_failed`, `render_failed` | 502 | `scene_image_failed` |
| `configuration` | 500 | `scene_image_configuration_invalid` |

### Side effects and ordering

- Proposals are held in memory (`InMemoryProposalStore`, 30-minute TTL, `infrastructure/persistence/in_memory_proposal_store.py`) and owner-bound. They are lost on restart and not shared between backend instances. Nothing is persisted before `POST /api/v1/runs`.
- With world tracking switched off, turns skip world extraction; a proposal always contains the model-extracted world; the story text is still generated. The switch is global (`GET`/`PUT …/settings/world-tracking`) and is read per decision.
- A turn runs all model calls first and writes once at the end ([persistence.md](./persistence.md)); a failed turn changes no world, story or revision, only its input becomes `failed`. Every successful turn creates exactly one new revision.
- Turns run in one thread pool per backend process (one Uvicorn process). At start the API sets every input still `pending` to `failed` with kind `interrupted` (message "Durch Neustart des Backends abgebrochen"); a half-finished turn is never resumed.
- `PATCH …/configuration` and turns use optimistic concurrency through the current revision; a stale revision gives 409 `revision_conflict`.
- Authorization is enforced in the application: every operation on a run takes the caller and checks the membership itself (`check_run_membership`, root architecture rule 12), not only by the router dependencies.

## Related

- [../architecture.md](../architecture.md): layer rules; the API depends on the application only through contracts.
- [../architecture/llm-integration.md](../architecture/llm-integration.md): story/extraction/summary calls, world tracking.
- [./domain-model.md](./domain-model.md): meaning of the state fields and the prompt-profile rules.
- [./persistence.md](./persistence.md): storage, atomic turn commit, prompt and model-setting versioning.
- [./application-composition.md](./application-composition.md): how the operations behind the endpoints are composed.
- Code: [api package](../../../Backend/src/story_game/api/), [errors.py](../../../Backend/src/story_game/api/errors.py), [routers](../../../Backend/src/story_game/api/routers/), [schemas](../../../Backend/src/story_game/api/schemas/), [initialization_errors.py](../../../Backend/src/story_game/application/initialization_errors.py).
