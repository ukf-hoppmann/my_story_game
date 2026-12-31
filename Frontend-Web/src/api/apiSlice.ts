import { createApi, fakeBaseQuery } from "@reduxjs/toolkit/query/react";
import {
  confirmRun,
  endSession,
  fetchSession,
  archiveSceneImage,
  createSceneImage,
  fetchImageCatalog,
  checkImageAccount,
  fetchImageAccounts,
  saveImageAccount,
  fetchImageSetting,
  fetchImageSettingHistory,
  importImageCatalog,
  saveImageSetting,
  fetchModelHistory,
  createPromptOption,
  editCharacter,
  fetchPromptHistory,
  fetchPromptProfileCatalog,
  fetchBackendVersion,
  fetchSceneImageAutomation,
  fetchSceneImageAutomationSetting,
  fetchSceneImageCapabilities,
  listAdminModels,
  applyModelToAllTasks,
  listPromptSets,
  listAdminPrompts,
  listRuns,
  listSceneImages,
  loadRun,
  fetchPlayerInput,
  proposeRun,
  resetModelSettings,
  selectImageAccount,
  selectPromptSet,
  archivePromptOption,
  listArchivedPromptOptions,
  purgePromptOption,
  removePromptOptions,
  restorePromptOption,
  resetPrompts,
  saveModelSetting,
  saveSceneImageAutomation,
  savePromptText,
  startPlaythrough,
  replayInput,
  submitTurn,
  updateConfiguration,
  abandonGoal,
  reopenGoal,
  recheckMainQuest,
  proposeMainQuest,
  startMainQuest,
  changeGoalStages,
  removeGoalEntry,
  fetchTurnSchedule,
  fetchWorldTracking,
  fetchWorldTrackingStatus,
  saveTurnSchedule,
  saveWorldTracking,
  fetchStorySummarySetting,
  saveStorySummarySetting,
} from "./client";
import { toQueryError, type QueryError } from "./queryError";
import type {
  AdminModelOverview,
  AdminPromptSetOverview,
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
  AdminModelSetting,
  AdminModelSettingList,
  AdminModelTask,
  ApplyModelToAllTasksRequest,
  AdminPromptKind,
  AdminPromptList,
  AdminPromptVersion,
  AdminPromptVersionList,
  CreatePromptOptionRequest,
  ConfirmRunProposalRequest,
  GameDocument,
  GameState,
  GoalCheckResult,
  GoalStageEdit,
  PlayTurnRequest,
  ProposeRunRequest,
  PromptProfileCatalog,
  RunProposal,
  ResetModelSettingsRequest,
  PromptOptionRef,
  RemovalResult,
  RemovePromptOptionsRequest,
  ResetPromptsRequest,
  RunSummary,
  SaveModelSettingRequest,
  SavePromptTextRequest,
  SceneImage,
  SceneImageAutomation,
  SceneImageAutomationSetting,
  SceneImageCapabilities,
  SessionInfo,
  PlayerInput,
  ReplayInputRequest,
  SubmittedTurn,
  EditCharacterRequest,
  UpdateConfigurationRequest,
  StorySummarySetting,
  TurnSchedule,
  TurnScheduleSetting,
  WorldTrackingSetting,
  WorldTrackingStatus,
  MainQuest,
} from "./types";

/** Names one goal of a run and the revision the action is based on. */
export interface GoalArgs {
  runId: string;
  goalId: string;
  baseRevision: number;
}

/**
 * Central RTK Query API slice. `client.ts` stays the actual transport (fetch
 * wrapper, auth-header injection, error normalization) — each endpoint here
 * is a thin `queryFn` around one of its typed functions, so RTK Query only
 * adds caching/hooks/tags on top rather than reimplementing the request
 * layer. New endpoints get added here as later roadmap steps need them.
 */
export const apiSlice = createApi({
  reducerPath: "api",
  baseQuery: fakeBaseQuery<QueryError>(),
  tagTypes: [
    "Session",
    "Run",
    "SceneImage",
    "SceneImageAutomation",
    "AdminPrompt",
    "AdminPromptSet",
    "AdminModel",
    "AdminImage",
    "ImageAccount",
    "WorldTracking",
    "StorySummary",
    "TurnSchedule",
  ],
  endpoints: (builder) => ({
    session: builder.query<SessionInfo, void>({
      queryFn: async () => {
        try {
          return { data: await fetchSession() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.session") };
        }
      },
      providesTags: ["Session"],
    }),
    // Not invalidating "Session": the page is left right after it.
    endSession: builder.mutation<string, void>({
      queryFn: async () => {
        try {
          return { data: (await endSession()).logout_url };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.endSession") };
        }
      },
    }),
    listAdminPrompts: builder.query<AdminPromptList, void>({
      queryFn: async () => {
        try {
          return { data: await listAdminPrompts() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.listAdminPrompts") };
        }
      },
      providesTags: ["AdminPrompt"],
    }),
    listPromptSets: builder.query<AdminPromptSetOverview, void>({
      queryFn: async () => {
        try {
          return { data: await listPromptSets() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.listPromptSets") };
        }
      },
      providesTags: ["AdminPromptSet"],
    }),
    selectPromptSet: builder.mutation<AdminPromptSetOverview, string>({
      queryFn: async (label) => {
        try {
          return { data: await selectPromptSet(label) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.selectPromptSet") };
        }
      },
      // The prompt entries and their history now come from another set.
      invalidatesTags: ["AdminPromptSet", "AdminPrompt"],
    }),
    listAdminModels: builder.query<AdminModelOverview, void>({
      queryFn: async () => {
        try {
          return { data: await listAdminModels() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.listAdminModels") };
        }
      },
      providesTags: ["AdminModel"],
    }),
    worldTracking: builder.query<WorldTrackingSetting, void>({
      queryFn: async () => {
        try {
          return { data: await fetchWorldTracking() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.worldTracking") };
        }
      },
      providesTags: ["WorldTracking"],
    }),
    saveWorldTracking: builder.mutation<WorldTrackingSetting, boolean>({
      queryFn: async (enabled) => {
        try {
          return { data: await saveWorldTracking(enabled) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.saveWorldTracking") };
        }
      },
      invalidatesTags: ["WorldTracking"],
    }),
    storySummarySetting: builder.query<StorySummarySetting, void>({
      queryFn: async () => {
        try {
          return { data: await fetchStorySummarySetting() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.storySummarySetting") };
        }
      },
      providesTags: ["StorySummary"],
    }),
    saveStorySummarySetting: builder.mutation<StorySummarySetting, number>({
      queryFn: async (interval) => {
        try {
          return { data: await saveStorySummarySetting(interval) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.saveStorySummarySetting") };
        }
      },
      invalidatesTags: ["StorySummary"],
    }),
    worldTrackingStatus: builder.query<WorldTrackingStatus, void>({
      queryFn: async () => {
        try {
          return { data: await fetchWorldTrackingStatus() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.worldTrackingStatus") };
        }
      },
      providesTags: ["WorldTracking"],
    }),
    turnSchedule: builder.query<TurnScheduleSetting, void>({
      queryFn: async () => {
        try {
          return { data: await fetchTurnSchedule() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.turnSchedule") };
        }
      },
      providesTags: ["TurnSchedule"],
    }),
    saveTurnSchedule: builder.mutation<TurnScheduleSetting, TurnSchedule>({
      queryFn: async (payload) => {
        try {
          return { data: await saveTurnSchedule(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.saveTurnSchedule") };
        }
      },
      invalidatesTags: ["TurnSchedule"],
    }),
    modelHistory: builder.query<AdminModelSettingList, AdminModelTask>({
      queryFn: async (task) => {
        try {
          return { data: await fetchModelHistory(task) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.modelHistory") };
        }
      },
      providesTags: ["AdminModel"],
    }),
    saveModelSetting: builder.mutation<AdminModelSetting, SaveModelSettingRequest>({
      queryFn: async (payload) => {
        try {
          return { data: await saveModelSetting(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.saveModelSetting") };
        }
      },
      invalidatesTags: ["AdminModel"],
    }),
    applyModelToAllTasks: builder.mutation<AdminModelSettingList, ApplyModelToAllTasksRequest>({
      queryFn: async (payload) => {
        try {
          return { data: await applyModelToAllTasks(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.applyModelToAllTasks") };
        }
      },
      invalidatesTags: ["AdminModel"],
    }),
    resetModelSettings: builder.mutation<AdminModelSettingList, ResetModelSettingsRequest>({
      queryFn: async (payload) => {
        try {
          return { data: await resetModelSettings(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.resetModelSettings") };
        }
      },
      invalidatesTags: ["AdminModel"],
    }),
    promptHistory: builder.query<AdminPromptVersionList, { kind: AdminPromptKind; key: string }>({
      queryFn: async ({ kind, key }) => {
        try {
          return { data: await fetchPromptHistory(kind, key) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.promptHistory") };
        }
      },
      providesTags: ["AdminPrompt"],
    }),
    savePromptText: builder.mutation<AdminPromptVersion, SavePromptTextRequest>({
      queryFn: async (payload) => {
        try {
          return { data: await savePromptText(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.savePromptText") };
        }
      },
      invalidatesTags: ["AdminPrompt"],
    }),
    createPromptOption: builder.mutation<AdminPromptVersion, CreatePromptOptionRequest>({
      queryFn: async (payload) => {
        try {
          return { data: await createPromptOption(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.createPromptOption") };
        }
      },
      invalidatesTags: ["AdminPrompt"],
    }),
    archivePromptOption: builder.mutation<void, PromptOptionRef>({
      queryFn: async (payload) => {
        try {
          return { data: await archivePromptOption(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.archivePromptOption") };
        }
      },
      invalidatesTags: ["AdminPrompt"],
    }),
    restorePromptOption: builder.mutation<void, PromptOptionRef>({
      queryFn: async (payload) => {
        try {
          return { data: await restorePromptOption(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.restorePromptOption") };
        }
      },
      invalidatesTags: ["AdminPrompt"],
    }),
    purgePromptOption: builder.mutation<void, PromptOptionRef>({
      queryFn: async (payload) => {
        try {
          return { data: await purgePromptOption(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.purgePromptOption") };
        }
      },
      invalidatesTags: ["AdminPrompt"],
    }),
    removePromptOptions: builder.mutation<RemovalResult, RemovePromptOptionsRequest>({
      queryFn: async (payload) => {
        try {
          return { data: await removePromptOptions(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.removePromptOptions") };
        }
      },
      invalidatesTags: ["AdminPrompt"],
    }),
    listArchivedPromptOptions: builder.query<AdminPromptVersionList, void>({
      queryFn: async () => {
        try {
          return { data: await listArchivedPromptOptions() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.listArchivedPromptOptions") };
        }
      },
      providesTags: ["AdminPrompt"],
    }),
    resetPrompts: builder.mutation<AdminPromptVersionList, ResetPromptsRequest>({
      queryFn: async (payload) => {
        try {
          return { data: await resetPrompts(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.resetPrompts") };
        }
      },
      invalidatesTags: ["AdminPrompt"],
    }),
    listRuns: builder.query<RunSummary[], void>({
      queryFn: async () => {
        try {
          const { runs } = await listRuns();
          return { data: runs };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.listRuns") };
        }
      },
      providesTags: ["Run"],
    }),
    promptProfileCatalog: builder.query<PromptProfileCatalog, void>({
      queryFn: async () => {
        try {
          const catalog = await fetchPromptProfileCatalog();
          return { data: catalog };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.promptProfileCatalog") };
        }
      },
    }),
    loadRun: builder.query<GameDocument, string>({
      queryFn: async (runId) => {
        try {
          const doc = await loadRun(runId);
          return { data: doc };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.loadRun") };
        }
      },
      providesTags: (_result, _error, runId) => [{ type: "Run", id: runId }],
    }),
    proposeRun: builder.mutation<RunProposal, ProposeRunRequest>({
      queryFn: async (payload) => {
        try {
          const proposal = await proposeRun(payload);
          return { data: proposal };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.proposeRun") };
        }
      },
    }),
    confirmRun: builder.mutation<GameDocument, ConfirmRunProposalRequest>({
      queryFn: async (payload) => {
        try {
          const doc = await confirmRun(payload);
          return { data: doc };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.confirmRun") };
        }
      },
      invalidatesTags: ["Run"],
    }),
    startPlaythrough: builder.mutation<GameDocument, string>({
      queryFn: async (runId) => {
        try {
          const doc = await startPlaythrough(runId);
          return { data: doc };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.startPlaythrough") };
        }
      },
      invalidatesTags: ["Run"],
    }),
    updateConfiguration: builder.mutation<GameState, { runId: string; payload: UpdateConfigurationRequest }>({
      queryFn: async ({ runId, payload }) => {
        try {
          return { data: await updateConfiguration(runId, payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.updateConfiguration") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    editCharacter: builder.mutation<
      GameState,
      { runId: string; entityId: string; payload: EditCharacterRequest }
    >({
      queryFn: async ({ runId, entityId, payload }) => {
        try {
          return { data: await editCharacter(runId, entityId, payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.editCharacter") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    // The three actions on a goal change the run like editing a character.
    abandonGoal: builder.mutation<GameState, GoalArgs>({
      queryFn: async ({ runId, goalId, baseRevision }) => {
        try {
          return { data: await abandonGoal(runId, goalId, { base_revision: baseRevision }) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.abandonGoal") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    reopenGoal: builder.mutation<GameState, GoalArgs>({
      queryFn: async ({ runId, goalId, baseRevision }) => {
        try {
          return { data: await reopenGoal(runId, goalId, { base_revision: baseRevision }) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.reopenGoal") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    changeGoalStages: builder.mutation<GameState, GoalArgs & { stages: GoalStageEdit[] }>({
      queryFn: async ({ runId, goalId, baseRevision, stages }) => {
        try {
          return { data: await changeGoalStages(runId, goalId, { base_revision: baseRevision, stages }) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.changeGoalStages") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    removeGoalEntry: builder.mutation<GameState, GoalArgs & { stage: number; entry: number }>({
      queryFn: async ({ runId, goalId, baseRevision, stage, entry }) => {
        try {
          return {
            data: await removeGoalEntry(runId, goalId, stage, entry, { base_revision: baseRevision }),
          };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.removeGoalEntry") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    recheckMainQuest: builder.mutation<GoalCheckResult, GoalArgs>({
      queryFn: async ({ runId, goalId, baseRevision }) => {
        try {
          return { data: await recheckMainQuest(runId, goalId, { base_revision: baseRevision }) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.recheckMainQuest") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    // A proposal stores nothing; only a conflict shows that the run moved on.
    proposeMainQuest: builder.mutation<MainQuest, { runId: string; baseRevision: number; rejectedTitles: string[] }>({
      queryFn: async ({ runId, baseRevision, rejectedTitles }) => {
        try {
          const payload = { base_revision: baseRevision, rejected_titles: rejectedTitles };
          return { data: await proposeMainQuest(runId, payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.proposeMainQuest") };
        }
      },
      invalidatesTags: (_result, error, { runId }) =>
        error?.code === "revision_conflict" ? [{ type: "Run", id: runId }] : [],
    }),
    startMainQuest: builder.mutation<GameState, { runId: string; baseRevision: number; quest: MainQuest }>({
      queryFn: async ({ runId, baseRevision, quest }) => {
        try {
          return { data: await startMainQuest(runId, { base_revision: baseRevision, ...quest }) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.startMainQuest") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "Run", id: runId }],
    }),
    submitTurn: builder.mutation<SubmittedTurn, { runId: string; payload: PlayTurnRequest }>({
      queryFn: async ({ runId, payload }) => {
        try {
          return { data: await submitTurn(runId, payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.submitTurn") };
        }
      },
    }),
    // "Ab hier neu erzählen". The answer's input is pending again; seeding the
    // cache with that keeps a stale `done` copy of the same id (unchanged text)
    // from ending the polling at once. The run reloads: later turns are archived.
    replayInput: builder.mutation<
      SubmittedTurn,
      { runId: string; inputId: string; payload: ReplayInputRequest & { player_input: string | null } }
    >({
      queryFn: async ({ runId, inputId, payload }) => {
        try {
          return { data: await replayInput(runId, inputId, payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.replayInput") };
        }
      },
      async onQueryStarted({ runId, payload }, { dispatch, queryFulfilled }) {
        try {
          const { data } = await queryFulfilled;
          dispatch(
            apiSlice.util.upsertQueryData("playerInput", { runId, inputId: data.input_id }, {
              input_id: data.input_id,
              text: payload.player_input,
              status: "pending",
              error: null,
              created_at: new Date().toISOString(),
              result: null,
            }),
          );
        } catch {
          // A refused replay changes nothing; the screen shows the error.
        }
      },
      invalidatesTags: ["Run"],
    }),
    // The screen polls this with `pollingInterval` until the input is done or
    // failed; a failed input is data here, not an error.
    playerInput: builder.query<PlayerInput, { runId: string; inputId: string }>({
      queryFn: async ({ runId, inputId }) => {
        try {
          return { data: await fetchPlayerInput(runId, inputId) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.playerInput") };
        }
      },
    }),
    imageCatalog: builder.query<ImageCatalog, void>({
      queryFn: async () => {
        try {
          return { data: await fetchImageCatalog() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.imageCatalog") };
        }
      },
      providesTags: ["AdminImage"],
    }),
    importImageCatalog: builder.mutation<ImageCatalogImportResult, string>({
      queryFn: async (toml) => {
        try {
          return { data: await importImageCatalog(toml) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.importImageCatalog") };
        }
      },
      invalidatesTags: ["AdminImage"],
    }),
    imageSetting: builder.query<ImageSettingResponse, void>({
      queryFn: async () => {
        try {
          return { data: await fetchImageSetting() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.imageSetting") };
        }
      },
      providesTags: ["AdminImage"],
    }),
    saveImageSetting: builder.mutation<ImageSettingVersion, ImageSettingFields>({
      queryFn: async (payload) => {
        try {
          return { data: await saveImageSetting(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.saveImageSetting") };
        }
      },
      invalidatesTags: ["AdminImage"],
    }),
    imageAccounts: builder.query<ImageAccounts, void>({
      queryFn: async () => {
        try {
          return { data: await fetchImageAccounts() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.imageAccounts") };
        }
      },
      providesTags: ["ImageAccount"],
    }),
    saveImageAccount: builder.mutation<
      SavedImageAccount,
      { accountId: string | null; input: ImageAccountInput }
    >({
      queryFn: async ({ accountId, input }) => {
        try {
          return { data: await saveImageAccount(accountId, input) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.saveImageAccount") };
        }
      },
      invalidatesTags: ["ImageAccount"],
    }),
    checkImageAccount: builder.mutation<{ status: ImageAccountCheck }, string>({
      queryFn: async (accountId) => {
        try {
          return { data: await checkImageAccount(accountId) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.checkImageAccount") };
        }
      },
    }),
    selectImageAccount: builder.mutation<ImageAccounts, string>({
      queryFn: async (accountId) => {
        try {
          return { data: await selectImageAccount(accountId) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.selectImageAccount") };
        }
      },
      invalidatesTags: ["ImageAccount"],
    }),
    imageSettingHistory: builder.query<ImageSettingHistory, void>({
      queryFn: async () => {
        try {
          return { data: await fetchImageSettingHistory() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.imageSettingHistory") };
        }
      },
      providesTags: ["AdminImage"],
    }),
    backendVersion: builder.query<string, void>({
      queryFn: async () => {
        try {
          return { data: await fetchBackendVersion() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.backendVersion") };
        }
      },
    }),
    sceneImageCapabilities: builder.query<SceneImageCapabilities, void>({
      queryFn: async () => {
        try {
          return { data: await fetchSceneImageCapabilities() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.sceneImageCapabilities") };
        }
      },
    }),
    sceneImageAutomation: builder.query<SceneImageAutomation, void>({
      queryFn: async () => {
        try {
          return { data: await fetchSceneImageAutomation() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.sceneImageAutomation") };
        }
      },
      providesTags: ["SceneImageAutomation"],
    }),
    sceneImageAutomationSetting: builder.query<SceneImageAutomationSetting, void>({
      queryFn: async () => {
        try {
          return { data: await fetchSceneImageAutomationSetting() };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.sceneImageAutomationSetting") };
        }
      },
      providesTags: ["SceneImageAutomation"],
    }),
    saveSceneImageAutomation: builder.mutation<SceneImageAutomationSetting, SceneImageAutomation>({
      queryFn: async (payload) => {
        try {
          return { data: await saveSceneImageAutomation(payload) };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.saveSceneImageAutomation") };
        }
      },
      invalidatesTags: ["SceneImageAutomation"],
    }),
    listSceneImages: builder.query<SceneImage[], string>({
      queryFn: async (runId) => {
        try {
          const { images } = await listSceneImages(runId);
          return { data: images };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.listSceneImages") };
        }
      },
      providesTags: (_result, _error, runId) => [{ type: "SceneImage", id: runId }],
    }),
    createSceneImage: builder.mutation<SceneImage, { runId: string; turnSequence?: number }>({
      queryFn: async ({ runId, turnSequence }) => {
        try {
          return {
            data:
              turnSequence === undefined
                ? await createSceneImage(runId)
                : await createSceneImage(runId, turnSequence),
          };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.createSceneImage") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "SceneImage", id: runId }],
    }),
    archiveSceneImage: builder.mutation<void, { runId: string; imageId: string }>({
      queryFn: async ({ runId, imageId }) => {
        try {
          await archiveSceneImage(runId, imageId);
          return { data: undefined };
        } catch (error) {
          return { error: toQueryError(error, "apiSlice.archiveSceneImage") };
        }
      },
      invalidatesTags: (_result, _error, { runId }) => [{ type: "SceneImage", id: runId }],
    }),
  }),
});

export const {
  useSessionQuery,
  useEndSessionMutation,
  useListPromptSetsQuery,
  useSelectPromptSetMutation,
  useListRunsQuery,
  usePromptProfileCatalogQuery,
  useLoadRunQuery,
  useProposeRunMutation,
  useConfirmRunMutation,
  useStartPlaythroughMutation,
  useSubmitTurnMutation,
  useEditCharacterMutation,
  useAbandonGoalMutation,
  useReopenGoalMutation,
  useRecheckMainQuestMutation,
  useProposeMainQuestMutation,
  useStartMainQuestMutation,
  useChangeGoalStagesMutation,
  useRemoveGoalEntryMutation,
  useUpdateConfigurationMutation,
  useReplayInputMutation,
  usePlayerInputQuery,
  useImageCatalogQuery,
  useImportImageCatalogMutation,
  useImageSettingQuery,
  useSaveImageSettingMutation,
  useImageSettingHistoryQuery,
  useImageAccountsQuery,
  useSaveImageAccountMutation,
  useCheckImageAccountMutation,
  useSelectImageAccountMutation,
  useBackendVersionQuery,
  useSceneImageCapabilitiesQuery,
  useLazySceneImageCapabilitiesQuery,
  useLazySceneImageAutomationQuery,
  useSceneImageAutomationSettingQuery,
  useSaveSceneImageAutomationMutation,
  useListSceneImagesQuery,
  useLazyListSceneImagesQuery,
  useCreateSceneImageMutation,
  useArchiveSceneImageMutation,
  useListAdminModelsQuery,
  useModelHistoryQuery,
  useSaveModelSettingMutation,
  useResetModelSettingsMutation,
  useApplyModelToAllTasksMutation,
  useWorldTrackingQuery,
  useSaveWorldTrackingMutation,
  useWorldTrackingStatusQuery,
  useStorySummarySettingQuery,
  useSaveStorySummarySettingMutation,
  useTurnScheduleQuery,
  useSaveTurnScheduleMutation,
  useListAdminPromptsQuery,
  usePromptHistoryQuery,
  useSavePromptTextMutation,
  useResetPromptsMutation,
  useCreatePromptOptionMutation,
  useArchivePromptOptionMutation,
  useListArchivedPromptOptionsQuery,
  usePurgePromptOptionMutation,
  useRemovePromptOptionsMutation,
  useRestorePromptOptionMutation,
} = apiSlice;
