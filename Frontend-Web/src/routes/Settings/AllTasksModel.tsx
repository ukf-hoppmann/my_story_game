import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useApplyModelToAllTasksMutation } from "../../api/apiSlice";
import type { AdminModelOverview } from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { commonModel, sharedModels, type SharedModel } from "./modelChoice";

function key({ provider_id, model_id }: SharedModel): string {
  return `${provider_id} · ${model_id}`;
}

/** Sets one model for every task at once; each task card can still differ.
 *  Keyed by the common model by its parent, so a change there replaces the
 *  draft. */
export function AllTasksModel({ overview }: { overview: AdminModelOverview }) {
  const { t } = useTranslation();
  const common = commonModel(overview);
  const models = sharedModels(overview);
  const current = common ? key(common) : "";
  const [draft, setDraft] = useState(current);
  const [applyToAll, state] = useApplyModelToAllTasksMutation();
  const chosen = models.find((model) => key(model) === draft);

  return (
    <div className="settings-all-models">
      <label className="settings-field">
        <span>{t("settings.modelForAll")}</span>
        <select value={draft} onChange={(event) => setDraft(event.target.value)}>
          {!common && (
            <option value="" disabled>
              {t("settings.modelsDiffer")}
            </option>
          )}
          {models.map((model) => (
            <option key={key(model)} value={key(model)}>
              {key(model)}
            </option>
          ))}
        </select>
      </label>
      <Button
        disabled={!chosen || draft === current || state.isLoading}
        onClick={() => chosen && applyToAll(chosen)}
      >
        {t("settings.applyToAll")}
      </Button>
      <ErrorBanner error={state.error} fallbackKey="settings.saveError" className="settings-error" />
    </div>
  );
}
