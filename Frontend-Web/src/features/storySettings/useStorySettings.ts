import { useState } from "react";
import { useUpdateConfigurationMutation } from "../../api/apiSlice";
import type { EditablePromptProfile, GameState } from "../../api/types";
import { matchingPresetId, type StylePresetValues } from "../../components/PromptProfile/stylePresets";

type Field = keyof EditablePromptProfile;

/** Refusals of `apply` that have their own text. */
export const SAVE_ERROR_KEYS: Record<string, string> = {
  revision_conflict: "play.settings.errors.revisionConflict",
};

/** Everything the story settings change; applied and discarded together. */
interface Draft {
  profile: EditablePromptProfile;
  questsEnabled: boolean;
}

/** Catalog category, profile field, and label key. */
export type SettingsRow = [category: string, field: Field, label: string];

/** The values the presets set, shown under "Eigene Kombination", in display order. */
const COMBINATION: SettingsRow[] = [
  ["prose_style", "prose_style", "proseStyle"],
  ["pacing", "pacing", "pacing"],
  ["length", "length", "length"],
  ["consequence", "consequence", "consequence"],
  ["challenge", "challenge", "challenge"],
];

/** The other values, in display order. */
const OTHERS: SettingsRow[] = [
  ["genre", "genre", "genre"],
  ["tone", "tone", "tone"],
  ["content_profile", "content_profile", "contentProfile"],
  ["perspective", "perspective", "perspective"],
  ["player_agency", "player_agency", "playerAgency"],
];

/** The editable part of the stored profile; an unset tone is left out. */
function editable(state: GameState): EditablePromptProfile {
  const { control_mode: _fixed, tone, ...profile } = state.configuration.prompt_profile;
  return tone ? { ...profile, tone } : profile;
}

function sameProfile(left: EditablePromptProfile, right: EditablePromptProfile): boolean {
  const fields = [...COMBINATION, ...OTHERS].map(([, field]) => field);
  return fields.every((field) => (left[field] ?? "") === (right[field] ?? ""));
}

/** The draft of the story profile and the quests switch of one running game.
 *  Nothing is stored until `apply`; a refused `apply` keeps the draft and
 *  calls `onConflict`. */
export function useStorySettings({
  runId,
  state,
  turnRunning,
  onConflict,
}: {
  runId: string;
  state: GameState;
  turnRunning: boolean;
  onConflict: () => void;
}) {
  const [updateConfiguration, updateState] = useUpdateConfigurationMutation();
  const [draft, setDraft] = useState<Draft | null>(null);

  const saved: Draft = { profile: editable(state), questsEnabled: state.configuration.quests_enabled };
  const current = draft?.profile ?? saved.profile;
  const questsEnabled = draft?.questsEnabled ?? saved.questsEnabled;
  const changed = !sameProfile(current, saved.profile) || questsEnabled !== saved.questsEnabled;
  const director = state.configuration.prompt_profile.control_mode === "director";
  const shown = ([, field]: SettingsRow) => !(director && field === "player_agency");

  function change(patch: Partial<Draft>) {
    updateState.reset();
    setDraft({ profile: current, questsEnabled, ...patch });
  }

  function edit(patch: Partial<EditablePromptProfile>) {
    change({ profile: { ...current, ...patch } });
  }

  function applyPreset(values: StylePresetValues) {
    const { proseStyle, ...rest } = values;
    edit({ prose_style: proseStyle, ...rest });
  }

  async function apply() {
    const { tone, ...profile } = current;
    const result = await updateConfiguration({
      runId,
      payload: {
        base_revision: state.revision,
        language: state.configuration.language,
        prompt_profile: tone ? { ...profile, tone } : profile,
        quests_enabled: questsEnabled,
      },
    });
    if ("error" in result) {
      onConflict();
    }
  }

  return {
    combinationRows: COMBINATION.filter(shown),
    otherRows: OTHERS.filter(shown),
    profile: current,
    questsEnabled,
    selectedPresetId: matchingPresetId({ ...current, proseStyle: current.prose_style }),
    changed,
    canApply: changed && !turnRunning && !updateState.isLoading,
    isApplied: updateState.isSuccess,
    saveError: updateState.error,
    edit,
    setQuestsEnabled: (enabled: boolean) => change({ questsEnabled: enabled }),
    applyPreset,
    apply,
    discard: () => setDraft(null),
  };
}
