import { useState } from "react";
import { useTranslation } from "react-i18next";
import { usePromptProfileCatalogQuery, useUpdateConfigurationMutation } from "../../api/apiSlice";
import type { EditablePromptProfile, GameState } from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { CategoryField } from "../../components/PromptProfile/CategoryField";
import { PresetGrid } from "../../components/PromptProfile/PresetGrid";
import { matchingPresetId, type StylePresetValues } from "../../components/PromptProfile/stylePresets";
import { ToggleField } from "../../components/ToggleField/ToggleField";
import { ChevronDownIcon } from "../../icons";
import "./StorySettings.css";

type Field = keyof EditablePromptProfile;

/** Everything this screen changes; applied and discarded together. */
interface Draft {
  profile: EditablePromptProfile;
  questsEnabled: boolean;
}

/** Catalog category, profile field, and label key, in display order. */
type Row = [category: string, field: Field, label: string];

/** The values the presets set, shown under "Eigene Kombination". */
const COMBINATION: Row[] = [
  ["prose_style", "prose_style", "proseStyle"],
  ["pacing", "pacing", "pacing"],
  ["length", "length", "length"],
  ["consequence", "consequence", "consequence"],
  ["challenge", "challenge", "challenge"],
];

const OTHERS: Row[] = [
  ["genre", "genre", "genre"],
  ["tone", "tone", "tone"],
  ["content_profile", "content_profile", "contentProfile"],
  ["perspective", "perspective", "perspective"],
  ["player_agency", "player_agency", "playerAgency"],
];

const SAVE_ERROR_KEYS: Record<string, string> = {
  revision_conflict: "play.settings.errors.revisionConflict",
};

/** The editable part of the stored profile; an unset tone is left out. */
function editable(state: GameState): EditablePromptProfile {
  const { control_mode: _fixed, tone, ...profile } = state.configuration.prompt_profile;
  return tone ? { ...profile, tone } : profile;
}

function sameProfile(left: EditablePromptProfile, right: EditablePromptProfile): boolean {
  const fields = [...COMBINATION, ...OTHERS].map(([, field]) => field);
  return fields.every((field) => (left[field] ?? "") === (right[field] ?? ""));
}

/** Changes the story profile and the quests switch of one running game. Nothing is stored until
 *  "Übernehmen"; the next turn is narrated with the stored profile. */
export function StorySettings({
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
  const { t } = useTranslation();
  const { data: catalog, error: catalogError } = usePromptProfileCatalogQuery();
  const [updateConfiguration, updateState] = useUpdateConfigurationMutation();
  const [draft, setDraft] = useState<Draft | null>(null);
  const [combinationOpen, setCombinationOpen] = useState(false);

  const saved: Draft = { profile: editable(state), questsEnabled: state.configuration.quests_enabled };
  const current = draft?.profile ?? saved.profile;
  const questsEnabled = draft?.questsEnabled ?? saved.questsEnabled;
  const changed = !sameProfile(current, saved.profile) || questsEnabled !== saved.questsEnabled;
  const director = state.configuration.prompt_profile.control_mode === "director";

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

  async function handleApply() {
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

  function rows(list: Row[]) {
    return list
      .filter(([, field]) => !(director && field === "player_agency"))
      .map(([categoryId, field, label]) => (
        <CategoryField
          key={field}
          category={catalog?.categories.find((category) => category.id === categoryId)}
          label={t(`wizard.labels.${label}`)}
          value={current[field] ?? ""}
          allowUnset={field === "tone"}
          onSelect={(value) => edit({ [field]: value })}
        />
      ));
  }

  return (
    <div className="story-settings">
      <header>
        <h1>{t("play.settings.title")}</h1>
        <p>{t("play.settings.scope")}</p>
      </header>

      <ErrorBanner error={catalogError} fallbackKey="play.settings.errors.catalog" />

      {catalog && (
        <>
          <section>
            <h2>{t("play.settings.narration")}</h2>
            <PresetGrid
              catalog={catalog}
              selectedId={matchingPresetId({ ...current, proseStyle: current.prose_style })}
              onSelect={applyPreset}
            />
            <Button
              variant="ghost"
              className={`story-settings-toggle${combinationOpen ? " story-settings-toggle--open" : ""}`}
              aria-expanded={combinationOpen}
              icon={<ChevronDownIcon aria-hidden="true" />}
              onClick={() => setCombinationOpen((open) => !open)}
            >
              {combinationOpen ? t("wizard.hideCustomCombo") : t("wizard.showCustomCombo")}
            </Button>
            {combinationOpen && <div className="story-settings-combination">{rows(COMBINATION)}</div>}
          </section>

          <section>{rows(OTHERS)}</section>

          <section>
            <ToggleField
              label={t("quests.label")}
              hint={t("quests.hint")}
              checked={questsEnabled}
              onChange={(checked) => change({ questsEnabled: checked })}
            />
          </section>

          {Boolean(updateState.error) && (
            <div role="alert">
              <ErrorBanner
                error={updateState.error}
                knownCodes={SAVE_ERROR_KEYS}
                fallbackKey="play.settings.errors.save"
              />
            </div>
          )}

          <div className="story-settings-actions">
            <span role="status">
              {turnRunning
                ? t("play.settings.turnRunning")
                : changed
                  ? t("play.settings.unsaved")
                  : updateState.isSuccess && t("play.settings.applied")}
            </span>
            <Button variant="ghost" disabled={!changed} onClick={() => setDraft(null)}>
              {t("play.settings.discard")}
            </Button>
            <Button disabled={!changed || turnRunning || updateState.isLoading} onClick={handleApply}>
              {t("play.settings.apply")}
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
