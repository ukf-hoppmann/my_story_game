import { useTranslation } from "react-i18next";
import { useSaveTurnScheduleMutation, useTurnScheduleQuery } from "../../api/apiSlice";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { formatDateTime } from "../../utils/formatDateTime";

/** Same limits as the backend: three extraction parts and the summary. */
const PARALLEL_CALLS = [1, 2, 3, 4];

/**
 * Which model calls of a turn run at the same time after the narration. Both
 * choices are saved at once and apply from the next turn, also in running games.
 */
export function TurnScheduleSettings() {
  const { t } = useTranslation();
  const { data, isLoading, error } = useTurnScheduleQuery();
  const [save, saveState] = useSaveTurnScheduleMutation();

  return (
    <div className="settings-group">
      <div className="settings-group-head">
        <h3>{t("settings.turnSchedule.title")}</h3>
      </div>
      {isLoading && <p className="settings-muted">{t("settings.turnSchedule.loading")}</p>}
      <ErrorBanner error={error} fallbackKey="settings.turnSchedule.loadError" className="settings-error" />
      {data && (
        <>
          <label className="settings-field settings-schedule-calls">
            <span>{t("settings.turnSchedule.maxParallelCalls")}</span>
            <select
              value={data.max_parallel_calls}
              disabled={saveState.isLoading}
              onChange={(event) =>
                save({
                  max_parallel_calls: Number(event.target.value),
                  summary_alongside_extraction: data.summary_alongside_extraction,
                })
              }
            >
              {PARALLEL_CALLS.map((calls) => (
                <option key={calls} value={calls}>
                  {calls === 1 ? t("settings.turnSchedule.oneByOne") : calls}
                </option>
              ))}
            </select>
          </label>
          <p className="settings-muted">{t("settings.turnSchedule.callsHint")}</p>
          <label className="settings-toggle">
            <input
              type="checkbox"
              checked={data.summary_alongside_extraction && data.max_parallel_calls > 1}
              disabled={saveState.isLoading || data.max_parallel_calls === 1}
              onChange={(event) =>
                save({
                  max_parallel_calls: data.max_parallel_calls,
                  summary_alongside_extraction: event.target.checked,
                })
              }
            />
            <span>{t("settings.turnSchedule.summaryAlongside")}</span>
          </label>
          <p className="settings-muted">{t("settings.turnSchedule.summaryHint")}</p>
          {data.updated_at && (
            <p className="settings-muted">
              {t("settings.turnSchedule.changed", {
                at: formatDateTime(data.updated_at),
                by: data.updated_by ?? t("settings.system"),
              })}
            </p>
          )}
          <ErrorBanner error={saveState.error} fallbackKey="settings.saveError" className="settings-error" />
        </>
      )}
    </div>
  );
}
