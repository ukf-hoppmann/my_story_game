import type {
  AdminModelOverview,
  AdminPromptSetOverview,
  AdminModelSetting,
  AdminModelSettingList,
  AdminModelTask,
  ApplyModelToAllTasksRequest,
  AdminPromptKind,
  AdminPromptList,
  AdminPromptVersion,
  AdminPromptVersionList,
  CreatePromptOptionRequest,
  ApiErrorBody,
  ConfirmRunProposalRequest,
  GameDocument,
  GameState,
  GoalActionRequest,
  GoalCheckResult,
  GoalStagesRequest,
  ImageAccountCheck,
  ImageAccountInput,
  ImageAccounts,
  SavedImageAccount,
  ImageCatalog,
  ImageCatalogImportResult,
  ImageSettingFields,
  ImageSettingHistory,
  ImageSettingResponse,
  ImageSettingVersion,
  MainQuest,
  PlayerInput,
  ReplayInputRequest,
  PlayTurnRequest,
  ProposeRunRequest,
  PromptProfileCatalog,
  ResetModelSettingsRequest,
  PromptOptionRef,
  RemovalResult,
  RemovePromptOptionsRequest,
  ResetPromptsRequest,
  RunProposal,
  RunSummaryList,
  SaveModelSettingRequest,
  SavePromptTextRequest,
  SceneImage,
  SceneImageAutomation,
  SceneImageAutomationSetting,
  SceneImageCapabilities,
  SessionInfo,
  SceneImageList,
  StorySummarySetting,
  SubmittedTurn,
  EditCharacterRequest,
  UpdateConfigurationRequest,
  TurnSchedule,
  TurnScheduleSetting,
  WorldTrackingSetting,
  WorldTrackingStatus,
  ProposeMainQuestRequest,
  StartMainQuestRequest,
} from "./types";

/** Where the backend is. `configureApi` may change it; read it where it is
 *  used, never copy it into another constant. */
export let API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

/** How the backend is reached and who the caller is. */
export interface ApiConnection {
  baseUrl: string;
  /** The app's session; `null` = browser with a cookie. */
  sessionToken: (() => string | null) | null;
}

let sessionToken: ApiConnection["sessionToken"] = null;

/** Changes the named parts of the connection; without a call the browser's
 *  cookie and the address of the build are used. */
export function configureApi(connection: Partial<ApiConnection>): void {
  if (connection.baseUrl !== undefined) {
    API_BASE_URL = connection.baseUrl;
  }
  if (connection.sessionToken !== undefined) {
    sessionToken = connection.sessionToken;
  }
}

function authentication(): { credentials: RequestCredentials; headers: Record<string, string> } {
  if (!sessionToken) {
    // The backend is another origin; without this the session cookie stays out.
    return { credentials: "include", headers: {} };
  }
  const token = sessionToken();
  return { credentials: "omit", headers: token ? { Authorization: `Bearer ${token}` } : {} };
}

/** Typed failure carrying the backend's error envelope ({error, detail, ...}). */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly body: ApiErrorBody;

  constructor(status: number, body: ApiErrorBody) {
    super(body.detail || body.error);
    this.status = status;
    this.code = body.error;
    this.body = body;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const { credentials, headers } = authentication();
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    credentials,
    headers: {
      "Content-Type": "application/json",
      ...headers,
      ...init?.headers,
    },
  });

  if (!response.ok) {
    let body: ApiErrorBody;
    try {
      body = (await response.json()) as ApiErrorBody;
    } catch {
      body = { error: "unknown_error", detail: response.statusText };
    }
    throw new ApiError(response.status, body);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

/** Who is signed in; also answers when nobody is. */
export async function fetchSession(): Promise<SessionInfo> {
  return request("/api/v1/session");
}

/** Ends the session; answers with the page that also ends it at the provider. */
export async function endSession(): Promise<{ logout_url: string }> {
  return request("/api/v1/auth/logout", { method: "POST" });
}

/** Exchanges the code of the app's login, with the secret it was started with,
 *  for a session. */
export async function redeemAppLogin(code: string, verifier: string): Promise<{ session_token: string }> {
  return request("/api/v1/auth/app/session", {
    method: "POST",
    body: JSON.stringify({ code, verifier }),
  });
}

export async function checkHealth(): Promise<{ status: string }> {
  return request("/health");
}

/** Public catalog of selectable story-creation options (genre, tone, ...).
 *  Requires no auth — used to render the wizard before/without a run. */
export async function fetchPromptProfileCatalog(): Promise<PromptProfileCatalog> {
  return request("/api/v1/prompt-profile");
}

export async function listRuns(): Promise<RunSummaryList> {
  return request("/api/v1/runs");
}

export async function loadRun(
  runId: string,
  revision?: number,
): Promise<GameDocument> {
  const query = revision ? `?revision=${revision}` : "";
  return request(`/api/v1/runs/${runId}${query}`);
}

export async function proposeRun(
  payload: ProposeRunRequest,
): Promise<RunProposal> {
  return request("/api/v1/runs/proposals", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function confirmRun(
  payload: ConfirmRunProposalRequest,
): Promise<GameDocument> {
  return request("/api/v1/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function startPlaythrough(runId: string): Promise<GameDocument> {
  return request(`/api/v1/runs/${runId}/playthroughs`, { method: "POST" });
}

export async function updateConfiguration(
  runId: string,
  payload: UpdateConfigurationRequest,
): Promise<GameState> {
  return request(`/api/v1/runs/${runId}/configuration`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function editCharacter(
  runId: string,
  entityId: string,
  payload: EditCharacterRequest,
): Promise<GameState> {
  return request(`/api/v1/runs/${runId}/characters/${entityId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

function goalAction<T>(
  runId: string,
  goalId: string,
  action: "abandon" | "reopen" | "check",
  payload: GoalActionRequest,
): Promise<T> {
  return request(`/api/v1/runs/${runId}/goals/${goalId}/${action}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Gives up an open goal. */
export async function abandonGoal(runId: string, goalId: string, payload: GoalActionRequest): Promise<GameState> {
  return goalAction(runId, goalId, "abandon", payload);
}

/** Opens an ended goal again. */
export async function reopenGoal(runId: string, goalId: string, payload: GoalActionRequest): Promise<GameState> {
  return goalAction(runId, goalId, "reopen", payload);
}

/** Has the model check an open quest against the turns since it began; answers
 *  only once the model did. */
export async function recheckMainQuest(
  runId: string,
  goalId: string,
  payload: GoalActionRequest,
): Promise<GoalCheckResult> {
  return goalAction(runId, goalId, "check", payload);
}

/** Has the model propose a new main quest; nothing is stored. Answers only
 *  once the model did. */
export async function proposeMainQuest(runId: string, payload: ProposeMainQuestRequest): Promise<MainQuest> {
  return request(`/api/v1/runs/${runId}/main-quest/proposals`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Starts a main quest with the texts the player settled on. */
export async function startMainQuest(runId: string, payload: StartMainQuestRequest): Promise<GameState> {
  return request(`/api/v1/runs/${runId}/main-quest`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Replaces all stages of an open goal. */
export async function changeGoalStages(
  runId: string,
  goalId: string,
  payload: GoalStagesRequest,
): Promise<GameState> {
  return request(`/api/v1/runs/${runId}/goals/${goalId}/stages`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Removes one counted entry of an open goal; positions from 0. */
export async function removeGoalEntry(
  runId: string,
  goalId: string,
  stage: number,
  entry: number,
  payload: GoalActionRequest,
): Promise<GameState> {
  return request(`/api/v1/runs/${runId}/goals/${goalId}/stages/${stage}/entries/${entry}/remove`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Stores the player's input; the backend narrates in the background and
 *  answers 202 at once with the input's id. Read its progress with
 *  `fetchPlayerInput`. */
export async function submitTurn(
  runId: string,
  payload: PlayTurnRequest,
): Promise<SubmittedTurn> {
  return request(`/api/v1/runs/${runId}/turns`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** "Ab hier neu erzählen": rewinds the run to before the input and narrates
 *  it again in the background; answers 202 with the input to follow (the same
 *  id for an unchanged text, a new one for an edited text). Later turns are
 *  archived, so the run must be reloaded. */
export async function replayInput(
  runId: string,
  inputId: string,
  payload: ReplayInputRequest,
): Promise<SubmittedTurn> {
  return request(`/api/v1/runs/${runId}/inputs/${inputId}/replay`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** One stored input: `pending`, `done` (with its turn result) or `failed`
 *  (with `error.kind`, `error.message` and, for a timeout, `timeout_seconds`). */
export async function fetchPlayerInput(
  runId: string,
  inputId: string,
): Promise<PlayerInput> {
  return request(`/api/v1/runs/${runId}/inputs/${inputId}`);
}

/** Version of the running backend (its installed package); `/health` needs no login. */
export async function fetchBackendVersion(): Promise<string> {
  const health = await request<{ version: string }>("/health");
  return health.version;
}

/** Whether scene images are enabled on this installation, and which models
 *  exist. Always answers 200 — a disabled feature is `enabled: false`. */
export async function fetchSceneImageCapabilities(): Promise<SceneImageCapabilities> {
  return request("/api/v1/scene-images/capabilities");
}

export async function listSceneImages(runId: string): Promise<SceneImageList> {
  return request(`/api/v1/runs/${runId}/scene-images`);
}

/** Starts a generation; answers 202 at once with the still-pending image.
 *  Without `turnSequence` the image is for the latest turn. */
export async function createSceneImage(runId: string, turnSequence?: number): Promise<SceneImage> {
  const url = `/api/v1/runs/${runId}/scene-images`;
  if (turnSequence === undefined) {
    return request(url, { method: "POST" });
  }
  return request(url, { method: "POST", body: JSON.stringify({ turn_sequence: turnSequence }) });
}

/** Moves one image to the trash (archives it); answers 204. */
export async function archiveSceneImage(runId: string, imageId: string): Promise<void> {
  return request(`/api/v1/runs/${runId}/scene-images/${imageId}`, { method: "DELETE" });
}

/** The image bytes, for an object URL. Fetched here instead of by an `<img src>`,
 *  so a failure arrives as an `ApiError` like every other one. */
export async function fetchSceneImageBlob(runId: string, imageId: string): Promise<Blob> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/runs/${runId}/scene-images/${imageId}/content`,
    authentication(),
  );
  if (!response.ok) {
    let body: ApiErrorBody;
    try {
      body = (await response.json()) as ApiErrorBody;
    } catch {
      body = { error: "unknown_error", detail: response.statusText };
    }
    throw new ApiError(response.status, body);
  }
  return response.blob();
}

/** A frontend-side failure that never reached the backend as a typed
 *  `ApiError` (network failure, JSON-parse failure, a synchronous JS
 *  exception before a request was dispatched) — see `queryError.ts`
 *  (TASK-030). Uses the same authenticated `request()` as every other call;
 *  deliberately excludes `401`s, which the frontend handles as a forced
 *  re-login instead (see `ErrorBanner`). */
export interface FrontendErrorReport {
  source: string;
  message: string;
  url?: string;
  user_agent?: string;
}

export async function reportFrontendError(payload: FrontendErrorReport): Promise<void> {
  return request("/api/v1/diagnostics/frontend-errors", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Admin only (backend answers 403 without the `admin` role): the active
 *  system prompts, each with where its current text came from. */
export async function listAdminPrompts(): Promise<AdminPromptList> {
  return request("/api/v1/admin/prompts");
}

/** Every version of one prompt entry, newest first. */
export async function fetchPromptHistory(
  kind: AdminPromptKind,
  key: string,
): Promise<AdminPromptVersionList> {
  const query = new URLSearchParams({ kind, key });
  return request(`/api/v1/admin/prompts/history?${query.toString()}`);
}

/** Saves the text as the entry's new active version; the old one stays in the history. */
export async function savePromptText(
  payload: SavePromptTextRequest,
): Promise<AdminPromptVersion> {
  return request("/api/v1/admin/prompts", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/** Adds a selectable option (genre, tone or prose style); it shows up in the wizard at once. */
export async function createPromptOption(
  payload: CreatePromptOptionRequest,
): Promise<AdminPromptVersion> {
  return request("/api/v1/admin/prompts/options", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

function optionQuery(payload: PromptOptionRef): string {
  return new URLSearchParams({ category: payload.category, option_id: payload.option_id }).toString();
}

/** Moves an option added in the UI to the trash; refused for shipped options and ones a story still uses. */
export async function archivePromptOption(payload: PromptOptionRef): Promise<void> {
  return request(`/api/v1/admin/prompts/options?${optionQuery(payload)}`, { method: "DELETE" });
}

/** The options in the trash, newest version of each. */
export async function listArchivedPromptOptions(): Promise<AdminPromptVersionList> {
  return request("/api/v1/admin/prompts/options/archived");
}

/** Takes an option out of the trash. */
export async function restorePromptOption(payload: PromptOptionRef): Promise<void> {
  return request("/api/v1/admin/prompts/options/restore", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Deletes an option in the trash for good, with its history. */
export async function purgePromptOption(payload: PromptOptionRef): Promise<void> {
  return request(`/api/v1/admin/prompts/options/archived?${optionQuery(payload)}`, { method: "DELETE" });
}

/** Archives or purges several options; every option gets its own outcome. */
export async function removePromptOptions(
  payload: RemovePromptOptionsRequest,
): Promise<RemovalResult> {
  return request("/api/v1/admin/prompts/options/removal", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Re-applies the shipped original as a new version, for one entry or (with `{}`) all. */
export async function resetPrompts(
  payload: ResetPromptsRequest,
): Promise<AdminPromptVersionList> {
  return request("/api/v1/admin/prompts/reset", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Admin only: the active model choice of every task plus the catalog models
 *  selectable for each. */
export async function listAdminModels(): Promise<AdminModelOverview> {
  return request("/api/v1/admin/models");
}

/** Admin only: the prompt sets of the package version and the active one. */
export async function listPromptSets(): Promise<AdminPromptSetOverview> {
  return request("/api/v1/admin/prompt-sets");
}

/** Admin only: makes one prompt set the active one for every game. */
export async function selectPromptSet(label: string): Promise<AdminPromptSetOverview> {
  return request("/api/v1/admin/prompt-sets", {
    method: "PUT",
    body: JSON.stringify({ label }),
  });
}

/** Admin only: the imported image models and LoRAs. */
export async function fetchImageCatalog(): Promise<ImageCatalog> {
  return request("/api/v1/admin/image/catalog");
}

/** Admin only: imports the text of a catalog TOML file (repeatable, missing entries stay). */
export async function importImageCatalog(toml: string): Promise<ImageCatalogImportResult> {
  return request("/api/v1/admin/image/catalog/import", {
    method: "POST",
    body: JSON.stringify({ toml }),
  });
}

export async function fetchImageSetting(): Promise<ImageSettingResponse> {
  return request("/api/v1/admin/image/setting");
}

/** Saves a new active version of the image setting. */
export async function saveImageSetting(payload: ImageSettingFields): Promise<ImageSettingVersion> {
  return request("/api/v1/admin/image/setting", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function fetchImageSettingHistory(): Promise<ImageSettingHistory> {
  return request("/api/v1/admin/image/setting/history");
}

/** The Modal accounts set up on the server, without address or token. */
export async function fetchImageAccounts(): Promise<ImageAccounts> {
  return request("/api/v1/admin/image/accounts");
}

/** Selects the account for new images of all games, effective from the next image. */
export async function selectImageAccount(accountId: string): Promise<ImageAccounts> {
  return request("/api/v1/admin/image/accounts/active", {
    method: "PUT",
    body: JSON.stringify({ account_id: accountId }),
  });
}

/** Enters a new account, or changes `accountId`; the answer carries the check of its token. */
export async function saveImageAccount(
  accountId: string | null,
  input: ImageAccountInput,
): Promise<SavedImageAccount> {
  const path = "/api/v1/admin/image/accounts";
  return request(accountId === null ? path : `${path}/${encodeURIComponent(accountId)}`, {
    method: accountId === null ? "POST" : "PUT",
    body: JSON.stringify(input),
  });
}

export async function checkImageAccount(accountId: string): Promise<{ status: ImageAccountCheck }> {
  return request(`/api/v1/admin/image/accounts/${encodeURIComponent(accountId)}/check`, {
    method: "POST",
  });
}

/** Whether world extraction runs, with who last changed it (admin only). */
export async function fetchWorldTracking(): Promise<WorldTrackingSetting> {
  return request("/api/v1/admin/settings/world-tracking");
}

/** Switches world extraction on or off for all games, effective from the next turn. */
export async function saveWorldTracking(enabled: boolean): Promise<WorldTrackingSetting> {
  return request("/api/v1/admin/settings/world-tracking", {
    method: "PUT",
    body: JSON.stringify({ enabled }),
  });
}

/** Whether world tracking is on; readable by every signed-in player. */
export async function fetchWorldTrackingStatus(): Promise<WorldTrackingStatus> {
  return request("/api/v1/settings/world-tracking");
}

/** After how many turns the story is summarized (admin only). */
export async function fetchStorySummarySetting(): Promise<StorySummarySetting> {
  return request("/api/v1/admin/settings/story-summary");
}

/** Changes the summary interval for all games, effective from the next turn. */
export async function saveStorySummarySetting(interval: number): Promise<StorySummarySetting> {
  return request("/api/v1/admin/settings/story-summary", {
    method: "PUT",
    body: JSON.stringify({ interval }),
  });
}

/** Which model calls of a turn overlap, with who last changed it (admin only). */
export async function fetchTurnSchedule(): Promise<TurnScheduleSetting> {
  return request("/api/v1/admin/settings/turn-schedule");
}

/** Changes the turn schedule for all games, effective from the next turn. */
export async function saveTurnSchedule(payload: TurnSchedule): Promise<TurnScheduleSetting> {
  return request("/api/v1/admin/settings/turn-schedule", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/** When scene images are created automatically; readable by every signed-in player. */
export async function fetchSceneImageAutomation(): Promise<SceneImageAutomation> {
  return request("/api/v1/settings/scene-image-automation");
}

/** The same rule with who last changed it (admin only). */
export async function fetchSceneImageAutomationSetting(): Promise<SceneImageAutomationSetting> {
  return request("/api/v1/admin/settings/scene-image-automation");
}

/** Changes the rule for all games, effective from the next turn. */
export async function saveSceneImageAutomation(
  payload: SceneImageAutomation,
): Promise<SceneImageAutomationSetting> {
  return request("/api/v1/admin/settings/scene-image-automation", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/** Every version of one task's model choice, newest first. */
export async function fetchModelHistory(task: AdminModelTask): Promise<AdminModelSettingList> {
  const query = new URLSearchParams({ task });
  return request(`/api/v1/admin/models/history?${query.toString()}`);
}

/** Saves the choice as the task's new active version; the old one stays in the history. */
export async function saveModelSetting(
  payload: SaveModelSettingRequest,
): Promise<AdminModelSetting> {
  return request("/api/v1/admin/models", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/** Admin only: makes one model the choice of every task. */
export async function applyModelToAllTasks(
  payload: ApplyModelToAllTasksRequest,
): Promise<AdminModelSettingList> {
  return request("/api/v1/admin/models/all", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

/** Re-applies the shipped original as a new version, for one task or (with `{}`) all. */
export async function resetModelSettings(
  payload: ResetModelSettingsRequest,
): Promise<AdminModelSettingList> {
  return request("/api/v1/admin/models/reset", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
