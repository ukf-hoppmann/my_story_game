import { useState } from "react";
import { useTranslation } from "react-i18next";
import { usePromptProfileCatalogQuery } from "../../api/apiSlice";
import type { GameState } from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { CategoryField } from "../../components/PromptProfile/CategoryField";
import { PresetGrid } from "../../components/PromptProfile/PresetGrid";
import { ToggleField } from "../../components/ToggleField/ToggleField";
import { useStorySettings, type SettingsRow } from "../../features/storySettings/useStorySettings";
import { ChevronDownIcon } from "../../icons";
import "./StorySettings.css";

const SAVE_ERROR_KEYS: Record<string, string> = {
  revision_conflict: "play.settings.errors.revisionConflict",
};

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
  const [combinationOpen, setCombinationOpen] = useState(false);
  const {
    combinationRows,
    otherRows,
    profile,
    questsEnabled,
    selectedPresetId,
    changed,
    canApply,
    isApplied,
    saveError,
    edit,
    setQuestsEnabled,
    applyPreset,
    apply,
    discard,
  } = useStorySettings({ runId, state, turnRunning, onConflict });

  function rows(list: SettingsRow[]) {
    return list.map(([categoryId, field, label]) => (
      <CategoryField
        key={field}
        category={catalog?.categories.find((category) => category.id === categoryId)}
        label={t(`wizard.labels.${label}`)}
        value={profile[field] ?? ""}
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
              selectedId={selectedPresetId}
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
            {combinationOpen && <div className="story-settings-combination">{rows(combinationRows)}</div>}
          </section>

          <section>{rows(otherRows)}</section>

          <section>
            <ToggleField
              label={t("quests.label")}
              hint={t("quests.hint")}
              checked={questsEnabled}
              onChange={setQuestsEnabled}
            />
          </section>

          {Boolean(saveError) && (
            <div role="alert">
              <ErrorBanner
                error={saveError}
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
                  : isApplied && t("play.settings.applied")}
            </span>
            <Button variant="ghost" disabled={!changed} onClick={discard}>
              {t("play.settings.discard")}
            </Button>
            <Button disabled={!canApply} onClick={apply}>
              {t("play.settings.apply")}
            </Button>
          </div>
        </>
      )}
    </div>
  );
}
