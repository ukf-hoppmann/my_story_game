import { createSlice, type PayloadAction } from "@reduxjs/toolkit";
import type {
  CharacterDecision,
  CharacterProfile,
  ConfirmRunProposalRequest,
  ControlMode,
  ItemDecision,
  MainQuest,
  MainQuestEdit,
  MainQuestStage,
  ProposeRunRequest,
  RunProposal,
  WorldState,
} from "../../api/types";
import {
  EMPTY_PROFILE,
  hasProfileText,
  profileTexts,
  type ProfileField,
} from "../../components/CharacterProfile/characterProfile";
import { hasStageTexts } from "../../components/GoalStages/stages";

export type WizardStep = "welt" | "figur" | "stil" | "review";

export interface WizardCharacterDraft {
  name: string;
  description: string;
  profile: CharacterProfile;
}

const EMPTY_CHARACTER: WizardCharacterDraft = { name: "", description: "", profile: EMPTY_PROFILE };

interface CharacterDecisionState {
  role: "player" | "npc";
  removed: boolean;
  /** Set once the user touches it; until then the proposal's text stands. */
  description?: string;
  profile?: CharacterProfile;
}

interface ItemDecisionState {
  removed: boolean;
}

interface WizardProposalState {
  proposalId: string;
  openingNarration: string;
  world: WorldState;
  suggestedPlayerEntityIds: string[];
  mainQuest: MainQuest | null;
}

/** Text fields set via the generic `fieldChanged` action — one entry per
 *  input across all three steps, so adding a new style field later doesn't
 *  need a new reducer. */
export type WizardTextField =
  | "title"
  | "premise"
  | "genre"
  | "tone"
  | "proseStyle"
  | "perspective"
  | "pacing"
  | "length"
  | "playerAgency"
  | "consequence"
  | "challenge"
  | "contentProfile"
  | "runName";

export interface WizardState {
  step: WizardStep;
  title: string;
  premise: string;
  genre: string;
  tone: string;
  proseStyle: string;
  perspective: string;
  pacing: string;
  length: string;
  playerAgency: string;
  consequence: string;
  challenge: string;
  contentProfile: string;
  controlMode: ControlMode;
  /** Whether the story gets a main quest. */
  questsEnabled: boolean;
  characters: WizardCharacterDraft[];
  runName: string;
  proposal: WizardProposalState | null;
  characterDecisions: Record<string, CharacterDecisionState>;
  itemDecisions: Record<string, ItemDecisionState>;
  /** The quest texts the user touched; until then the proposal's stand. */
  mainQuestEdit: MainQuestEdit;
}

const initialState: WizardState = {
  step: "welt",
  title: "",
  premise: "",
  genre: "",
  tone: "",
  proseStyle: "",
  perspective: "",
  pacing: "",
  length: "",
  playerAgency: "",
  consequence: "",
  challenge: "",
  contentProfile: "",
  controlMode: "player",
  questsEnabled: true,
  characters: [EMPTY_CHARACTER],
  runName: "",
  proposal: null,
  characterDecisions: {},
  itemDecisions: {},
  mainQuestEdit: {},
};

const wizardSlice = createSlice({
  name: "wizard",
  initialState,
  reducers: {
    fieldChanged(state, action: PayloadAction<{ field: WizardTextField; value: string }>) {
      state[action.payload.field] = action.payload.value;
    },
    stepChanged(state, action: PayloadAction<WizardStep>) {
      state.step = action.payload;
    },
    controlModeChanged(state, action: PayloadAction<ControlMode>) {
      state.controlMode = action.payload;
      // A player controls exactly one character — collapse to the first
      // draft (keeping whatever the user already typed) when switching away
      // from director mode's multi-character list.
      if (action.payload === "player" && state.characters.length > 1) {
        state.characters = [state.characters[0]];
      }
    },
    questsToggled(state, action: PayloadAction<boolean>) {
      state.questsEnabled = action.payload;
    },
    characterAdded(state) {
      state.characters.push(EMPTY_CHARACTER);
    },
    characterRemoved(state, action: PayloadAction<number>) {
      state.characters.splice(action.payload, 1);
      if (state.characters.length === 0) {
        state.characters.push(EMPTY_CHARACTER);
      }
    },
    characterFieldChanged(
      state,
      action: PayloadAction<{ index: number; field: "name" | "description"; value: string }>,
    ) {
      const { index, field, value } = action.payload;
      const character = state.characters[index];
      if (character) {
        character[field] = value;
      }
    },
    characterProfileChanged(
      state,
      action: PayloadAction<{ index: number; field: ProfileField; value: string }>,
    ) {
      const { index, field, value } = action.payload;
      const character = state.characters[index];
      if (character) {
        character.profile = { ...character.profile, [field]: value };
      }
    },
    proposalReceived(state, action: PayloadAction<RunProposal>) {
      const proposal = action.payload;
      state.proposal = {
        proposalId: proposal.proposal_id,
        openingNarration: proposal.continuation.narration,
        world: proposal.world,
        suggestedPlayerEntityIds: proposal.suggested_player_entity_ids,
        mainQuest: proposal.main_quest,
      };
      state.mainQuestEdit = {};
      state.runName = state.title.trim() || proposal.suggested_title;
      state.step = "review";

      // A player controls exactly one character, so only one may be preselected.
      const suggestedPlayerIds =
        state.controlMode === "player"
          ? proposal.suggested_player_entity_ids.slice(0, 1)
          : proposal.suggested_player_entity_ids;
      state.characterDecisions = {};
      state.itemDecisions = {};
      for (const entity of proposal.world.entities) {
        if (entity.kind === "character") {
          state.characterDecisions[entity.id] = {
            role: suggestedPlayerIds.includes(entity.id) ? "player" : "npc",
            removed: false,
          };
        } else if (entity.kind === "item") {
          state.itemDecisions[entity.id] = { removed: false };
        }
      }
    },
    characterRoleChanged(state, action: PayloadAction<{ entityId: string; role: "player" | "npc" }>) {
      const decision = state.characterDecisions[action.payload.entityId];
      if (decision) {
        // Same rule as above: choosing a new player releases the previous one.
        if (state.controlMode === "player" && action.payload.role === "player") {
          for (const other of Object.values(state.characterDecisions)) {
            other.role = "npc";
          }
        }
        decision.role = action.payload.role;
      }
    },
    characterRemovalToggled(state, action: PayloadAction<string>) {
      const decision = state.characterDecisions[action.payload];
      if (decision) {
        decision.removed = !decision.removed;
      }
    },
    characterDescriptionEdited(state, action: PayloadAction<{ entityId: string; value: string }>) {
      const decision = state.characterDecisions[action.payload.entityId];
      if (decision) {
        decision.description = action.payload.value;
      }
    },
    characterProfileEdited(
      state,
      action: PayloadAction<{ entityId: string; field: ProfileField; value: string }>,
    ) {
      const { entityId, field, value } = action.payload;
      const decision = state.characterDecisions[entityId];
      const entity = state.proposal?.world.entities.find((item) => item.id === entityId);
      if (decision && entity) {
        decision.profile = { ...(decision.profile ?? profileTexts(entity.profile)), [field]: value };
      }
    },
    itemRemovalToggled(state, action: PayloadAction<string>) {
      const decision = state.itemDecisions[action.payload];
      if (decision) {
        decision.removed = !decision.removed;
      }
    },
    mainQuestEdited(state, action: PayloadAction<{ field: "title" | "description"; value: string }>) {
      state.mainQuestEdit[action.payload.field] = action.payload.value;
    },
    mainQuestStagesEdited(state, action: PayloadAction<MainQuestStage[]>) {
      state.mainQuestEdit.stages = action.payload;
    },
    wizardReset() {
      return initialState;
    },
  },
});

export const {
  fieldChanged,
  stepChanged,
  controlModeChanged,
  questsToggled,
  characterAdded,
  characterRemoved,
  characterFieldChanged,
  characterProfileChanged,
  characterDescriptionEdited,
  characterProfileEdited,
  proposalReceived,
  characterRoleChanged,
  characterRemovalToggled,
  itemRemovalToggled,
  mainQuestEdited,
  mainQuestStagesEdited,
  wizardReset,
} = wizardSlice.actions;

export default wizardSlice.reducer;

/** Builds the propose-run request from the collected Welt/Figur/Stil
 *  answers. Characters with an empty name are dropped — an unnamed draft
 *  row is not a real character seed. */
export function buildProposeRequest(state: WizardState): ProposeRunRequest {
  return {
    initial_prompt: state.premise,
    control_mode: state.controlMode,
    controllable_characters: state.characters
      .filter((character) => character.name.trim().length > 0)
      .map((character) => ({
        name: character.name.trim(),
        description: character.description.trim() || undefined,
        // Director mode does not offer it: there only the proposal is edited.
        profile:
          state.controlMode === "player" && hasProfileText(character.profile) ? character.profile : undefined,
      })),
    language: "de",
    quests_enabled: state.questsEnabled,
    prompt_profile: {
      genre: state.genre,
      tone: state.tone.trim() || undefined,
      prose_style: state.proseStyle,
      perspective: state.perspective,
      pacing: state.pacing,
      length: state.length,
      player_agency: state.playerAgency,
      consequence: state.consequence,
      challenge: state.challenge,
      content_profile: state.contentProfile,
    },
  };
}

/** In player mode the character may stay blank (the user then picks the player
 *  from the proposal), but a description or profile without a name would be
 *  dropped by `buildProposeRequest` — the Figur step asks for the name instead. */
export function isPlayerNameMissing(state: WizardState): boolean {
  const character = state.characters[0];
  return (
    state.controlMode === "player" &&
    character !== undefined &&
    character.name.trim().length === 0 &&
    (character.description.trim().length > 0 || hasProfileText(character.profile))
  );
}

/** Whether at least one character in the proposal is marked as the player
 *  and not removed — the review step requires this before starting the
 *  run, since a run with nobody to play is not meaningful. */
export function hasPlayableCharacter(state: WizardState): boolean {
  return Object.values(state.characterDecisions).some(
    (decision) => decision.role === "player" && !decision.removed,
  );
}

/** The proposed main quest with the user's changes; `null` without one. */
export function editedMainQuest(state: WizardState): MainQuest | null {
  const proposed = state.proposal?.mainQuest;
  return proposed ? { ...proposed, ...state.mainQuestEdit } : null;
}

/** A proposed main quest needs all its texts before the story can start. */
export function hasCompleteMainQuest(state: WizardState): boolean {
  const quest = editedMainQuest(state);
  return (
    !quest ||
    (quest.title.trim().length > 0 && quest.description.trim().length > 0 && hasStageTexts(quest.stages))
  );
}

/** The quest texts that differ from the proposal; `undefined` if none does. */
function changedMainQuest(state: WizardState): MainQuestEdit | undefined {
  const proposed = state.proposal?.mainQuest;
  const quest = editedMainQuest(state);
  if (!proposed || !quest) {
    return undefined;
  }
  const changes: MainQuestEdit = {};
  if (quest.title !== proposed.title) {
    changes.title = quest.title;
  }
  if (quest.description !== proposed.description) {
    changes.description = quest.description;
  }
  if (JSON.stringify(quest.stages) !== JSON.stringify(proposed.stages)) {
    changes.stages = quest.stages;
  }
  return Object.keys(changes).length > 0 ? changes : undefined;
}

export function buildConfirmRequest(state: WizardState): ConfirmRunProposalRequest {
  if (!state.proposal) {
    throw new Error("buildConfirmRequest called without a proposal");
  }

  const characterDecisions: CharacterDecision[] = Object.entries(state.characterDecisions).map(
    ([entity_id, decision]) => ({ entity_id, ...decision }),
  );
  const itemDecisions: ItemDecision[] = Object.entries(state.itemDecisions).map(
    ([entity_id, decision]) => ({ entity_id, removed: decision.removed }),
  );

  const mainQuest = changedMainQuest(state);

  return {
    proposal_id: state.proposal.proposalId,
    run_name: state.runName.trim() || undefined,
    character_decisions: characterDecisions,
    item_decisions: itemDecisions,
    ...(mainQuest && { main_quest: mainQuest }),
  };
}
