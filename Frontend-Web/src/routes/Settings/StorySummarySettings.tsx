import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  useSaveStorySummarySettingMutation,
  useStorySummarySettingQuery,
} from "../../api/apiSlice";
import type { StorySummarySetting } from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { formatDateTime } from "../../utils/formatDateTime";

/** Same limits as the backend. */
const MIN_INTERVAL = 1;
const MAX_INTERVAL = 20;

/** Keyed by the time of the last change by its parent, so a save replaces the draft. */
function IntervalForm({ setting }: { setting: StorySummarySetting }) {
  const { t } = useTranslation();
  // Text, not a number, so the field can be emptied while typing.
  const [draft, setDraft] = useState(String(setting.interval));
  const [save, saveState] = useSaveStorySummarySettingMutation();

  const turns = Number(draft);
  const valid = Number.isInteger(turns) && turns >= MIN_INTERVAL && turns <= MAX_INTERVAL;

  return (
    <>
      <label className="settings-field">
        <span>{t("settings.storySummary.label")}</span>
        <input
          type="number"
          min={MIN_INTERVAL}
          max={MAX_INTERVAL}
          step={1}
          value={draft}
          aria-invalid={!valid}
          onChange={(event) => setDraft(event.target.value)}
        />
      </label>
      {!valid && (
        <p className="settings-error" role="alert">
          {t("settings.storySummary.invalid", { min: MIN_INTERVAL, max: MAX_INTERVAL })}
        </p>
      )}
      <p className="settings-muted">{t("settings.storySummary.hint")}</p>
      {setting.updated_at && (
        <p className="settings-muted">
          {t("settings.storySummary.changed", {
            at: formatDateTime(setting.updated_at),
            by: setting.updated_by ?? t("settings.system"),
          })}
        </p>
      )}
      <ErrorBanner error={saveState.error} fallbackKey="settings.saveError" className="settings-error" />
      <div className="settings-entry-actions">
        <Button
          disabled={!valid || turns === setting.interval || saveState.isLoading}
          onClick={() => void save(turns)}
        >
          {t("settings.storySummary.save")}
        </Button>
      </div>
    </>
  );
}

/** After how many turns the story is summarized, for all games. */
export function StorySummarySettings() {
  const { t } = useTranslation();
  const { data, isLoading, error } = useStorySummarySettingQuery();

  return (
    <div className="settings-group">
      <div className="settings-group-head">
        <h3>{t("settings.storySummary.title")}</h3>
      </div>
      {isLoading && <p className="settings-muted">{t("settings.storySummary.loading")}</p>}
      <ErrorBanner error={error} fallbackKey="settings.storySummary.loadError" className="settings-error" />
      {data && <IntervalForm key={data.updated_at ?? "none"} setting={data} />}
    </div>
  );
}
