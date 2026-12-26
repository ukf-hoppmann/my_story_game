import { useTranslation } from "react-i18next";
import { useSaveWorldTrackingMutation, useWorldTrackingQuery } from "../../api/apiSlice";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { ToggleField } from "../../components/ToggleField/ToggleField";
import { formatDateTime } from "../../utils/formatDateTime";
import { StorySummarySettings } from "./StorySummarySettings";
import { TurnScheduleSettings } from "./TurnScheduleSettings";

/**
 * Global game switches. World tracking can be turned off for weak local
 * models: then no world extraction runs on turns (a story start always
 * extracts), and the change applies from the next turn, also in running games.
 * Below it: which model calls of a turn run at the same time, and after how
 * many turns the story is summarized.
 */
export function GameSettings() {
  const { t } = useTranslation();
  const { data, isLoading, error } = useWorldTrackingQuery();
  const [save, saveState] = useSaveWorldTrackingMutation();

  return (
    <section className="settings-section">
      <div className="settings-section-head">
        <h2>{t("settings.gameHeading")}</h2>
      </div>
      {isLoading && <p className="settings-muted">{t("settings.worldTracking.loading")}</p>}
      <ErrorBanner error={error} fallbackKey="settings.worldTracking.loadError" className="settings-error" />
      {data && (
        <div className="settings-group">
          <ToggleField
            label={t("settings.worldTracking.label")}
            hint={t("settings.worldTracking.hint")}
            checked={data.enabled}
            disabled={saveState.isLoading}
            onChange={save}
          />
          {data.updated_at && (
            <p className="settings-muted">
              {t("settings.worldTracking.changed", {
                at: formatDateTime(data.updated_at),
                by: data.updated_by ?? t("settings.system"),
              })}
            </p>
          )}
          <ErrorBanner
            error={saveState.error}
            fallbackKey="settings.saveError"
            className="settings-error"
          />
        </div>
      )}
      <TurnScheduleSettings />
      <StorySummarySettings />
    </section>
  );
}
