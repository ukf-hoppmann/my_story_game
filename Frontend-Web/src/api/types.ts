// Hand-written types mirroring the backend's Pydantic schemas
// (Backend/src/story_game/api/schemas/). Deliberately maintained without
// OpenAPI code generation while the frontend remains a small MVP — see
// Frontend-Web/README.md for the original rationale, carried over here.

export type GameRunStatus = "draft" | "active" | "paused" | "completed";
export type GameRole = "owner" | "player";
export type ControlMode = "player" | "director";
export type ActorRole = "player" | "npc" | "neutral";
export type GoalKind = "main" | "side";
export type GoalStatus = "open" | "completed" | "failed" | "abandoned";
export type EntityKind = "character" | "location" | "item" | "creature" | "faction";
export type RelationKind =
  | "located_in"
  | "possesses"
  | "contains"
  | "member_of"
  | "knows"
  | "allied_with"
  | "hostile_to"
  | "related_to";
export type VisibilityScope = "public" | "player_known" | "actor_known" | "director_only";

export interface ControllableCharacterSeed {
  name: string;
  description?: string;
  profile?: CharacterProfile;
}

export interface RunSummary {
  id: string;
  name: string;
  status: GameRunStatus;
  current_revision: number;
  game_role: GameRole;
  updated_at: string;
}

export interface RunSummaryList {
  runs: RunSummary[];
}

export interface GameRunMember {
  issuer: string;
  subject: string;
  game_role: GameRole;
  controlled_entity_ids: string[];
}

export interface GameRun {
  id: string;
  name: string;
  status: GameRunStatus;
  current_revision: number;
  members: GameRunMember[];
  created_at: string;
  updated_at: string;
}

export interface Visibility {
  scope: VisibilityScope;
  actor_id: string | null;
}

export type Gender = "male" | "female" | "diverse";

/** What is fixed about a character; an empty string means unknown. */
export interface CharacterProfile {
  age: string;
  gender: Gender | "";
  appearance: string;
  background: string;
  traits: string;
  abilities: string;
}

export interface WorldEntity {
  id: string;
  kind: EntityKind;
  label: string;
  description: string;
  actor: { role: ActorRole } | null;
  conditions: { name: string; description: string }[];
  aliases: string[];
  /** Story-turn sequence from which the entry is history only; null or missing = active. */
  inactive_at?: number | null;
  /** Only characters have one; `edited_by_user` marks an edit during the game,
   *  `name_settled` a label no turn changes again. */
  profile?: (CharacterProfile & { edited_by_user?: boolean; name_settled?: boolean }) | null;
}

export interface EntityLink {
  id: string;
  source_id: string;
  target_id: string;
  kind: RelationKind;
  visibility: Visibility;
  quantity: number | null;
  description: string | null;
}

export interface Fact {
  id: string;
  statement: string;
  visibility: Visibility;
  subject_id: string | null;
  /** Story-turn sequence from which the fact is history only; null or missing = active. */
  inactive_at?: number | null;
  /** "scene" = counts until the scene changes; missing = permanent. */
  lifetime?: "permanent" | "scene";
}

/** A fact an actor (the player, an NPC, ...) has learned — and possibly
 *  since forgotten. `learned_at`/`forgotten_at` are story-turn sequence
 *  numbers, not timestamps. */
export interface KnowledgeEntry {
  actor_id: string;
  fact_id: string;
  learned_at: number;
  forgotten_at: number | null;
}

/** A world "law"/boundary, shaped like a Fact but conceptually distinct.
 *  Not surfaced in any screen yet. */
export interface WorldRule {
  id: string;
  statement: string;
  visibility: Visibility;
}

/** Something counted for a stage, with the turn it happened in. */
export interface GoalStageEntry {
  name: string;
  counted_at: number;
}

/** What has to be achieved, how often, and what is counted already. */
export interface GoalStage {
  text: string;
  target: number;
  entries: GoalStageEntry[];
}

export interface Goal {
  id: string;
  kind: GoalKind;
  title: string;
  description: string;
  status: GoalStatus;
  /** The player characters the goal belongs to; none means the story as a whole. */
  owner_entity_ids: string[];
  /** Story-turn sequence it began at; `null` for a quest from the opening. */
  started_at: number | null;
  /** Story-turn sequence it ended at; `null` while it is open. */
  ended_at: number | null;
  /** One to three; a simple quest has one with target 1. */
  stages: GoalStage[];
}

export interface WorldState {
  entities: WorldEntity[];
  links: EntityLink[];
  facts: Fact[];
  knowledge: KnowledgeEntry[];
  rules: WorldRule[];
  goals: Goal[];
  scene_location_ids: string[];
}

export interface StoryTurn {
  id: string;
  sequence: number;
  /** `null` for a turn the story continued without an input. */
  player_input: string | null;
  narration: string;
  based_on_revision: number;
  resulting_revision: number;
  completed_at: string;
  /** The stored player input this turn answers. */
  input_id?: string | null;
}

/** One immutable segment of the summary chain (TASK-032): appended, never replaced. */
export interface StorySummarySegment {
  from_sequence: number;
  through_sequence: number;
  text: string;
  based_on_revision: number;
}

export interface StoryInitialization {
  prompt: string;
  narration: string;
  completed_at: string;
}

export interface StoryState {
  turns: StoryTurn[];
  summaries: StorySummarySegment[];
  current_turn_sequence: number;
  initialization: StoryInitialization | null;
}

/** The stored story configuration of a run; `control_mode` is fixed once created. */
export interface GameConfiguration {
  language: string;
  prompt_profile: Omit<EditablePromptProfile, "tone"> & { tone?: string | null; control_mode: ControlMode };
  narrative_boundaries: string[];
  prompt_package_id: string;
  prompt_package_version: string;
  quests_enabled: boolean;
}

export interface GameState {
  run_id: string;
  revision: number;
  configuration: GameConfiguration;
  world: WorldState;
  story: StoryState;
}

export interface GameDocument {
  schema_version: 1;
  game_run: GameRun;
  game_state: GameState;
  /** The run's latest pending or failed input, if any. */
  open_input?: PlayerInputSummary | null;
  /** Suggested next moves after the latest turn; presentation data, not game state. */
  continuation_options: string[];
}

/** The story-creation config fields a user can choose (genre, tone, ...).
 *  Deliberately typed as `string`, not literal unions: the allowed values
 *  are served live by `GET /api/v1/prompt-profile` and must be sourced from
 *  there (see PromptProfileCatalog below), not hardcoded on the frontend. */
export interface EditablePromptProfile {
  genre: string;
  /** Optional: when omitted, no tone text is rendered and the genre's own
   *  implied mood applies undiluted. */
  tone?: string;
  prose_style: string;
  perspective: string;
  pacing: string;
  length: string;
  player_agency: string;
  consequence: string;
  challenge: string;
  content_profile: string;
}

export interface PromptProfileOption {
  id: string;
  description: string;
}

export interface PromptProfileCategory {
  id: string;
  default_option_id: string;
  options: PromptProfileOption[];
}

/** Response of `GET /api/v1/prompt-profile` — the live source of truth for
 *  every selectable option in the story-creation wizard. */
export interface PromptProfileCatalog {
  package_id: string;
  package_version: string;
  categories: PromptProfileCategory[];
}

export interface ProposeRunRequest {
  initial_prompt: string;
  control_mode: ControlMode;
  controllable_characters: ControllableCharacterSeed[];
  language?: string;
  prompt_profile?: EditablePromptProfile;
  quests_enabled?: boolean;
}

/** A stage of a proposed quest. */
export interface MainQuestStage {
  text: string;
  target: number;
}

/** A main quest that is proposed, not started: of the opening or in the game. */
export interface MainQuest {
  title: string;
  description: string;
  stages: MainQuestStage[];
}

/** Body of `POST /runs/{id}/main-quest/proposals`. */
export interface ProposeMainQuestRequest {
  base_revision: number;
  /** Titles of the proposals the player turned down. */
  rejected_titles: string[];
}

/** Body of `POST /runs/{id}/main-quest`. */
export type StartMainQuestRequest = MainQuest & { base_revision: number };

/** Changes to the proposed main quest; a missing text stays as proposed. */
export type MainQuestEdit = Partial<MainQuest>;

/** Narration prose plus the player's suggested next moves (TASK-033/034). */
export interface Continuation {
  narration: string;
  options: string[];
}

export interface RunProposal {
  proposal_id: string;
  continuation: Continuation;
  world: WorldState;
  suggested_player_entity_ids: string[];
  suggested_title: string;
  /** `null` without quests, or when the opening delivered none. */
  main_quest: MainQuest | null;
}

/** `description` and `profile` are complete new texts; a missing one keeps
 *  what the proposal says. */
export interface CharacterDecision {
  entity_id: string;
  role: "player" | "npc";
  removed: boolean;
  description?: string;
  profile?: CharacterProfile;
}

export interface ItemDecision {
  entity_id: string;
  removed: boolean;
}

export interface ConfirmRunProposalRequest {
  proposal_id: string;
  run_name?: string;
  character_decisions: CharacterDecision[];
  item_decisions: ItemDecision[];
  main_quest?: MainQuestEdit;
}

export interface UpdateConfigurationRequest {
  base_revision: number;
  language: string;
  prompt_profile: EditablePromptProfile;
  /** Missing keeps the stored value. */
  quests_enabled?: boolean;
}

/** The complete new description and profile, not a patch. A missing name or
 *  missing aliases stay as they are; `aliases` replaces all of them. */
export interface EditCharacterRequest {
  base_revision: number;
  name?: string;
  aliases?: string[];
  description: string;
  profile: CharacterProfile;
}

/** Body of the three actions on one goal (abandon, reopen, check). */
export interface GoalActionRequest {
  base_revision: number;
}

/** One stage as the user wants it; `keeps` is the position of the former stage
 *  whose entries stay. */
export interface GoalStageEdit {
  text: string;
  target: number;
  keeps: number | null;
}

/** Body of `POST /runs/{id}/goals/{goal_id}/stages`. */
export interface GoalStagesRequest extends GoalActionRequest {
  stages: GoalStageEdit[];
}

/** Something „Noch mal prüfen“ counted; `stage` is the position from 0. */
export interface CountedEntry {
  stage: number;
  name: string;
  turn: number;
  quote: string;
}

/** Answer of `POST /runs/{id}/goals/{goal_id}/check`; `game_state` has a new
 *  revision when something was counted or the quest ended. `quote` is the
 *  passage that shows a failure or the last new entry of a completed quest. */
export interface GoalCheckResult {
  outcome: "open" | "completed" | "failed";
  quote: string | null;
  counted: CountedEntry[];
  game_state: GameState;
}

/** Body of `POST /runs/{id}/turns`; `null` lets the story continue. */
export interface PlayTurnRequest {
  player_input: string | null;
}

/** Body of `POST /runs/{id}/inputs/{input_id}/replay`; no text (or the stored
 *  one) re-narrates the input unchanged. */
export interface ReplayInputRequest {
  player_input?: string | null;
}

/** Error kinds are StoryTurnErrorKind values plus `model_timeout`,
 *  `interrupted` and `internal_error`. */
export interface PlayerInputError {
  kind: string;
  message: string;
  timeout_seconds: number | null;
}

export type PlayerInputStatus = "pending" | "done" | "failed" | "archived";

export interface PlayerInputSummary {
  input_id: string;
  text: string | null;
  status: PlayerInputStatus;
  error: PlayerInputError | null;
  created_at: string;
}

/** `GET /runs/{id}/inputs/{input_id}`; `result` is set only when done. */
export interface PlayerInput extends PlayerInputSummary {
  result: TurnResult | null;
}

/** Answer of `POST /runs/{id}/turns` (202). */
export interface SubmittedTurn {
  input_id: string;
  status: "pending";
}

export interface TurnResult {
  state: GameState;
  continuation: Continuation;
  proposed_change_count: number;
  summary_failed: boolean;
  summary_failure_message: string | null;
}

export type ImagePromptStyle = "tags" | "sentences";

export interface SceneImageLora {
  file: string;
  weight: number;
  /** Chosen trigger words; empty or missing means all words of the LoRA. */
  trigger_words?: string[];
}

export type SceneImageStatus = "pending" | "ready" | "failed";

export interface SceneImage {
  image_id: string;
  run_id: string;
  turn_sequence: number;
  status: SceneImageStatus;
  model: string | null;
  prompt_style: ImagePromptStyle;
  loras: SceneImageLora[];
  refine: boolean;
  refine_model: string | null;
  refine_strength: number;
  width: number;
  height: number;
  seed: number;
  prompt: string | null;
  compact_prompt: string | null;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface SceneImageList {
  images: SceneImage[];
}

export interface SessionInfo {
  authenticated: boolean;
  username: string | null;
  is_admin: boolean;
}

export interface SceneImageCapabilities {
  enabled: boolean;
  turn_window: number | null;
}

export interface ApiErrorBody {
  error: string;
  detail: string;
  [key: string]: unknown;
}

export type AdminPromptKind = "task" | "option" | "directive" | "image_style";
export type AdminPromptSource = "toml_seed" | "ui" | "toml_reset";

/** One stored version of a system-prompt entry (admin settings). */
export interface AdminPromptVersion {
  version_id: string;
  kind: AdminPromptKind;
  /** Task/directive id, or `<category>/<option>` for an option. */
  key: string;
  text: string;
  is_default: boolean;
  task_ids: string[];
  source: AdminPromptSource;
  created_at: string;
  created_by: string | null;
  is_active: boolean;
  /** True while the active version is an edit made in the UI. */
  is_modified: boolean;
  /** True for an option added in the UI: it has no shipped original and can be removed. */
  is_custom: boolean;
}

export interface AdminPromptList {
  package_id: string;
  package_version: string;
  entries: AdminPromptVersion[];
}

export interface AdminPromptVersionList {
  versions: AdminPromptVersion[];
}

export interface SavePromptTextRequest {
  kind: AdminPromptKind;
  key: string;
  text: string;
}

/** A new selectable option; only genre, tone and prose_style accept one. */
export interface CreatePromptOptionRequest {
  category: string;
  option_id: string;
  text: string;
}

/** Names one option: the category and the id after the slash of its key. */
export interface PromptOptionRef {
  category: string;
  option_id: string;
}

export type RemovalMode = "archive" | "purge";
export type RemovalStatus = "done" | "in_use" | "protected" | "not_archived" | "not_found";

/** Archive (trash) or purge (delete for good); without `options`, every option the mode applies to. */
export interface RemovePromptOptionsRequest {
  mode: RemovalMode;
  options?: PromptOptionRef[];
}

export interface RemovalOutcome {
  /** `<category>/<option>` */
  key: string;
  status: RemovalStatus;
  message: string;
}

export interface RemovalResult {
  outcomes: RemovalOutcome[];
}

/** Name one entry, one `kind`, or send `{}` to reset the whole package. */
export interface ResetPromptsRequest {
  kind?: AdminPromptKind;
  key?: string;
}

export type AdminModelTask = "story" | "extraction" | "summary" | "scene_image";

/** One stored version of a task's model choice (admin settings). */
export interface AdminModelSetting {
  version_id: string;
  task: AdminModelTask;
  /** Logical id of a model in the backend's `llm.toml` catalog. */
  model_ref: string;
  temperature: number | null;
  max_output_tokens: number | null;
  source: AdminPromptSource;
  created_at: string;
  created_by: string | null;
  is_active: boolean;
  /** True while the active version is an edit made in the UI. */
  is_modified: boolean;
}

/** A catalog model that may be selected for `task`. */
export interface AdminModelCandidate {
  task: AdminModelTask;
  model_ref: string;
  provider_id: string;
  model_id: string;
}

export interface AdminPromptSet {
  label: string;
  is_active: boolean;
}

export interface AdminPromptSetOverview {
  active: string;
  sets: AdminPromptSet[];
}

export interface AdminModelOverview {
  settings: AdminModelSetting[];
  candidates: AdminModelCandidate[];
}

export interface AdminModelSettingList {
  versions: AdminModelSetting[];
}

export interface SaveModelSettingRequest {
  task: AdminModelTask;
  model_ref: string;
  temperature: number | null;
  max_output_tokens: number | null;
}

/** Name one task, or send `{}` to reset every task. */
export interface ApplyModelToAllTasksRequest {
  provider_id: string;
  model_id: string;
}

export interface ResetModelSettingsRequest {
  task?: AdminModelTask;
}

/** Global admin switch: whether world extraction runs (admin view). */
export interface WorldTrackingSetting {
  enabled: boolean;
  updated_at: string | null;
  updated_by: string | null;
}

/** What every player may see of the switch. */
export interface WorldTrackingStatus {
  enabled: boolean;
}

/** Summarize every `interval` turns, for all games; `updated_*` is null until first saved. */
export interface StorySummarySetting {
  interval: number;
  updated_at: string | null;
  updated_by: string | null;
}

/** Which model calls of a turn overlap after the narration. */
export interface TurnSchedule {
  max_parallel_calls: number;
  summary_alongside_extraction: boolean;
}

/** The same with who last changed it (admin view). */
export interface TurnScheduleSetting extends TurnSchedule {
  updated_at: string | null;
  updated_by: string | null;
}

/** When a scene image is created without a click: `every_turns` turns after the latest one. */
export interface SceneImageAutomation {
  enabled: boolean;
  every_turns: number;
}

/** The same with who last changed it (admin view). */
export interface SceneImageAutomationSetting extends SceneImageAutomation {
  updated_at: string | null;
  updated_by: string | null;
}

/** One Modal account; its address and token never leave the backend. */
export interface ImageAccount {
  account_id: string;
  label: string;
  /** Entered here, not set up in the server's file. */
  editable: boolean;
  /** False when the stored access data cannot be decrypted any more. */
  readable: boolean;
}

/** The accounts and the one that renders new images (admin view). `active_account_id` can
 *  name an account that is no longer set up; no image is made until another one is chosen. */
export interface ImageAccounts {
  accounts: ImageAccount[];
  /** False while the server has no key to store entered accounts with. */
  can_edit: boolean;
  active_account_id: string | null;
  updated_at: string | null;
  updated_by: string | null;
}

/** Admin image catalog and setting (`/api/v1/admin/image/...`). */
export interface ImageCatalogModel {
  key: string;
  name: string;
  adapter_name: string;
  prompt_style: ImagePromptStyle;
  lora_kind: string | null;
  steps: number | null;
  guidance: number | null;
  capabilities: string[];
}

export interface ImageCatalogLora {
  file: string;
  label: string;
  group: string;
  kind: string;
  strength: number;
  min_strength: number | null;
  max_strength: number | null;
  trigger_words: string[];
  sensitive: boolean;
  model_keys: string[];
  description: string;
  assistant_notes: string;
  source_name: string | null;
}

export interface ImageCatalog {
  models: ImageCatalogModel[];
  loras: ImageCatalogLora[];
}

export interface ImageCatalogSkippedEntry {
  kind: "model" | "lora";
  key: string;
  reason: string;
}

export interface ImageCatalogImportResult {
  models_added: number;
  models_updated: number;
  loras_added: number;
  loras_updated: number;
  skipped: ImageCatalogSkippedEntry[];
}

export interface ImageSettingFields {
  model_key: string;
  loras: SceneImageLora[];
  max_loras: number;
  refine_enabled: boolean;
  refine_model_key: string | null;
  refine_strength: number;
  negative_prompt: string | null;
  refine_negative_prompt: string | null;
}

export interface ImageSettingVersion extends ImageSettingFields {
  version_id: string;
  created_at: string;
  created_by: string | null;
  is_active: boolean;
}

/** `setting` is null until an admin saved one; the configured defaults apply then. */
export interface ImageSettingResponse {
  setting: ImageSettingVersion | null;
}

export interface ImageSettingHistory {
  versions: ImageSettingVersion[];
}

/** Entered access data; on a change an empty field keeps the stored value. */
export interface ImageAccountInput {
  label: string;
  url: string;
  key: string;
  secret: string;
}

export type ImageAccountCheck = "valid" | "rejected" | "unreachable";

export interface SavedImageAccount {
  account_id: string;
  accounts: ImageAccounts;
  check: ImageAccountCheck;
}
