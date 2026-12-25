import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  useSaveSceneImageAutomationMutation,
  useSceneImageAutomationSettingQuery,
  useSceneImageCapabilitiesQuery,
} from "../../api/apiSlice";
import type { SceneImageAutomationSetting } from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { formatDateTime } from "../../utils/formatDateTime";

/** Same limits as the backend. */
const MIN_EVERY_TURNS = 1;
const MAX_EVERY_TURNS = 50;

/** Keyed by the time of the last change by its parent, so a save replaces the draft. */
function AutomationForm({ setting }: { setting: SceneImageAutomationSetting }) {
  const { t } = useTranslation();
  const [enabled, setEnabled] = useState(setting.enabled);
  // Text, not a number, so the field can be emptied while typing.
  const [everyTurns, setEveryTurns] = useState(String(setting.every_turns));
  const [save, saveState] = useSaveSceneImageAutomationMutation();

  const turns = Number(everyTurns);
  const valid = Number.isInteger(turns) && turns >= MIN_EVERY_TURNS && turns <= MAX_EVERY_TURNS;
  const unchanged = enabled === setting.enabled && turns === setting.every_turns;

  return (
    <>
      <label className="settings-toggle">
        <input type="checkbox" checked={enabled} onChange={(event) => setEnabled(event.target.checked)} />
        <span>{t("settings.images.automation.enabled")}</span>
      </label>
      <label className="settings-field settings-automation-turns">
        <span>{t("settings.images.automation.everyTurns")}</span>
        <input
          type="number"
          min={MIN_EVERY_TURNS}
          max={MAX_EVERY_TURNS}
          step={1}
          value={everyTurns}
          onChange={(event) => setEveryTurns(event.target.value)}
        />
      </label>
      <p className="settings-muted">{t("settings.images.automation.hint")}</p>
      {setting.updated_at && (
        <p className="settings-muted">
          {t("settings.images.automation.changed", {
            at: formatDateTime(setting.updated_at),
            by: setting.updated_by ?? t("settings.system"),
          })}
        </p>
      )}
      <ErrorBanner error={saveState.error} fallbackKey="settings.saveError" className="settings-error" />
      <div className="settings-entry-actions">
        <Button
          disabled={!valid || unchanged || saveState.isLoading}
          onClick={() => void save({ enabled, every_turns: turns })}
        >
          {t("settings.images.automation.save")}
        </Button>
      </div>
    </>
  );
}

/**
 * When a scene image is created without a click: every x turns, for all games.
 * Independent of the image catalog and of the setting for how an image is made.
 */
export function ImageAutomationSettings() {
  const { t } = useTranslation();
  const { data, isLoading, error } = useSceneImageAutomationSettingQuery();
  const { data: capabilities } = useSceneImageCapabilitiesQuery();

  return (
    <div className="settings-group">
      <div className="settings-group-head">
        <h3>{t("settings.images.automation.title")}</h3>
      </div>
      {capabilities?.enabled === false && (
        <p className="settings-muted" role="note">
          {t("settings.images.automation.featureOff")}
        </p>
      )}
      {isLoading && <p className="settings-muted">{t("settings.images.automation.loading")}</p>}
      <ErrorBanner error={error} fallbackKey="settings.images.automation.loadError" className="settings-error" />
      {data && <AutomationForm key={data.updated_at ?? "none"} setting={data} />}
    </div>
  );
}
