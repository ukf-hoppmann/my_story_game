// The page „Stil“: the story profile and the quests switch of a running game.
// Nothing is stored until „Übernehmen“; leaving with changes asks first.
import { useId, useState } from "react";
import { useTranslation } from "react-i18next";
import { usePromptProfileCatalogQuery } from "@web/api/apiSlice";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { PresetGrid } from "@web/components/PromptProfile/PresetGrid";
import { SAVE_ERROR_KEYS, useStorySettings } from "@web/features/storySettings/useStorySettings";
import { ChevronDownIcon } from "@web/icons";
import type { GamePageProps } from "../../ui/gamePage";
import { useLeaveGuard } from "../../ui/leave";
import { Sheet } from "../../ui/Sheet";
import { LoadState } from "../../ui/states";
import { OptionRows } from "./OptionRows";
import "./StorySettings.css";

export function StorySettingsPage({ runId, doc, session }: GamePageProps) {
  const { t } = useTranslation();
  const id = useId();
  const { data: catalog, error: catalogError, refetch } = usePromptProfileCatalogQuery();
  const [combinationOpen, setCombinationOpen] = useState(false);
  const { turnRunning } = session;
  const settings = useStorySettings({ runId, state: doc.game_state, turnRunning, onConflict: session.refetch });
  const { profile, changed, questsEnabled, saveError } = settings;
  const leaving = useLeaveGuard(changed, settings.discard);
  const status = turnRunning
    ? t("play.settings.turnRunning")
    : !changed && settings.isApplied && t("play.settings.applied");

  if (!catalog) {
    return (
      <div className="page">
        <LoadState error={catalogError} onRetry={refetch} fallbackKey="play.settings.errors.catalog" />
      </div>
    );
  }

  const select = (field: string, value: string) => settings.edit({ [field]: value });

  return (
    <>
      <div className="page style-page">
        <p className="style-scope">{t("play.settings.scope")}</p>

        <h2>{t("play.settings.narration")}</h2>
        <PresetGrid catalog={catalog} selectedId={settings.selectedPresetId} onSelect={settings.applyPreset} />
        <button
          type="button"
          className="style-combination"
          aria-expanded={combinationOpen}
          onClick={() => setCombinationOpen(!combinationOpen)}
        >
          {combinationOpen ? t("wizard.hideCustomCombo") : t("wizard.showCustomCombo")}
          <ChevronDownIcon className={combinationOpen ? "icon-up" : "icon-right"} aria-hidden="true" />
        </button>
        {combinationOpen && (
          <OptionRows rows={settings.combinationRows} catalog={catalog} profile={profile} onSelect={select} />
        )}

        <h2>{t("app.style.world")}</h2>
        <OptionRows rows={settings.otherRows} catalog={catalog} profile={profile} onSelect={select} />

        <button
          type="button"
          role="switch"
          className="style-switch"
          aria-checked={questsEnabled}
          aria-labelledby={`${id}-quests`}
          aria-describedby={`${id}-quests-hint`}
          onClick={() => settings.setQuestsEnabled(!questsEnabled)}
        >
          <span>
            <span id={`${id}-quests`} className="style-switch-label">
              {t("quests.label")}
            </span>
            <span id={`${id}-quests-hint`}>{t("quests.hint")}</span>
          </span>
          <span className="style-switch-track" aria-hidden="true">
            <span />
          </span>
        </button>
      </div>

      {(changed || status || Boolean(saveError)) && (
        <div className="style-bar">
          {Boolean(saveError) && (
            <div role="alert">
              <ErrorBanner error={saveError} knownCodes={SAVE_ERROR_KEYS} fallbackKey="play.settings.errors.save" />
            </div>
          )}
          {status && <p role="status">{status}</p>}
          {changed && (
            <div className="style-actions">
              <button type="button" className="app-button" onClick={settings.discard}>
                {t("play.settings.discard")}
              </button>
              <button
                type="button"
                className="app-button app-button--gold"
                disabled={!settings.canApply}
                onClick={() => void settings.apply()}
              >
                {t("play.settings.apply")}
              </button>
            </div>
          )}
        </div>
      )}

      {leaving.asking && (
        <Sheet title={t("app.style.leaveTitle")} onClose={leaving.stay}>
          <p className="sheet-message">{t("app.style.leaveMessage")}</p>
          <div className="sheet-actions">
            <button type="button" className="app-button app-button--wine" onClick={leaving.leave}>
              {t("app.style.leaveConfirm")}
            </button>
            <button type="button" className="app-button" onClick={leaving.stay}>
              {t("app.style.stay")}
            </button>
          </div>
        </Sheet>
      )}
    </>
  );
}
