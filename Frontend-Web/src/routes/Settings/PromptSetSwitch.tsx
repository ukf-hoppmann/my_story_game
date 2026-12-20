import { useTranslation } from "react-i18next";
import { useListPromptSetsQuery, useSelectPromptSetMutation } from "../../api/apiSlice";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";

/**
 * Test feature: chooses which prompt set (one prompt text of the package
 * version) is active for every game. The prompt tabs edit the active set.
 * Self-contained so it can be removed together with the backend's prompt sets.
 */
export function PromptSetSwitch() {
  const { t } = useTranslation();
  const { data, error } = useListPromptSetsQuery();
  const [select, selectState] = useSelectPromptSetMutation();

  if (!data && !error) {
    return null;
  }

  return (
    <div className="settings-promptset">
      {data && (
        <label className="settings-field settings-promptset-field">
          <span>{t("settings.promptSet.label")}</span>
          <select
            value={data.active}
            disabled={selectState.isLoading}
            onChange={(event) => void select(event.target.value)}
          >
            {data.sets.map((set) => (
              <option key={set.label} value={set.label} disabled={set.missing_options.length > 0}>
                {set.missing_options.length > 0
                  ? t("settings.promptSet.incomplete", { label: set.label })
                  : set.label}
              </option>
            ))}
          </select>
        </label>
      )}
      <p className="settings-muted">{t("settings.promptSet.hint")}</p>
      <ErrorBanner error={error} fallbackKey="settings.promptSet.loadError" className="settings-error" />
      <ErrorBanner
        error={selectState.error}
        fallbackKey="settings.promptSet.switchError"
        className="settings-error"
      />
    </div>
  );
}
