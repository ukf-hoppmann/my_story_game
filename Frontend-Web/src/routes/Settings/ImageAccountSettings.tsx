import { useState } from "react";
import { useTranslation } from "react-i18next";
import {
  useImageAccountsQuery,
  useSceneImageCapabilitiesQuery,
  useSelectImageAccountMutation,
} from "../../api/apiSlice";
import type { ImageAccounts } from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { formatDateTime } from "../../utils/formatDateTime";
import { ImageAccountManager } from "./ImageAccountManager";

/** Keyed by the active account and its last change by its parent, so a save replaces the draft. */
function AccountForm({ data }: { data: ImageAccounts }) {
  const { t } = useTranslation();
  const active = data.active_account_id;
  const [draft, setDraft] = useState(active ?? "");
  const [select, selectState] = useSelectImageAccountMutation();
  const activeIsMissing =
    active !== null && !data.accounts.some((account) => account.account_id === active);

  return (
    <>
      {activeIsMissing && (
        <p className="settings-error" role="alert">
          {t("settings.images.account.missing", { account: active })}
        </p>
      )}
      <label className="settings-field">
        <span>{t("settings.images.account.label")}</span>
        <select value={draft} onChange={(event) => setDraft(event.target.value)}>
          {activeIsMissing && (
            <option value={active} disabled>
              {t("settings.images.account.missingOption", { account: active })}
            </option>
          )}
          {data.accounts.map((account) => (
            <option key={account.account_id} value={account.account_id}>
              {account.label}
            </option>
          ))}
        </select>
      </label>
      <p className="settings-muted">{t("settings.images.account.hint")}</p>
      {data.updated_at && (
        <p className="settings-muted">
          {t("settings.images.account.changed", {
            at: formatDateTime(data.updated_at),
            by: data.updated_by ?? t("settings.system"),
          })}
        </p>
      )}
      <ErrorBanner error={selectState.error} fallbackKey="settings.saveError" className="settings-error" />
      <div className="settings-entry-actions">
        <Button disabled={draft === active || selectState.isLoading} onClick={() => void select(draft)}>
          {t("settings.images.account.save")}
        </Button>
      </div>
    </>
  );
}

/**
 * Which Modal account renders new images, for all games. The accounts can
 * change in a file on the server, so they are loaded anew on every visit. Shows
 * nothing while scene images are switched off: there are no accounts then.
 */
export function ImageAccountSettings() {
  const { t } = useTranslation();
  const { data: capabilities } = useSceneImageCapabilitiesQuery();
  const enabled = capabilities?.enabled === true;
  const { data, isLoading, error } = useImageAccountsQuery(undefined, {
    skip: !enabled,
    refetchOnMountOrArgChange: true,
  });

  if (!enabled) {
    return null;
  }
  return (
    <div className="settings-group">
      <div className="settings-group-head">
        <h3>{t("settings.images.account.title")}</h3>
      </div>
      <p className="settings-muted">{t("settings.images.account.setup")}</p>
      {isLoading && <p className="settings-muted">{t("settings.images.account.loading")}</p>}
      <ErrorBanner error={error} fallbackKey="settings.images.account.loadError" className="settings-error" />
      {data && data.accounts.length === 0 && (
        <p className="settings-muted" role="note">
          {t("settings.images.account.none")}
        </p>
      )}
      {data && data.accounts.length > 0 && (
        <AccountForm key={`${data.active_account_id}-${data.updated_at}`} data={data} />
      )}
      {data && <ImageAccountManager data={data} />}
    </div>
  );
}
