import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useCheckImageAccountMutation, useSaveImageAccountMutation } from "../../api/apiSlice";
import type { ImageAccount, ImageAccountCheck, ImageAccountInput, ImageAccounts } from "../../api/types";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";

const FIELDS = ["label", "url", "key", "secret"] as const;

interface CheckOutcome {
  account: string;
  status: ImageAccountCheck;
}

/** A new account (`account` null) needs every field; a change only the name. */
function AccountEditor({
  account,
  onSaved,
  onCancel,
}: {
  account: ImageAccount | null;
  onSaved: (outcome: CheckOutcome) => void;
  onCancel: () => void;
}) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState<ImageAccountInput>({
    label: account?.label ?? "",
    url: "",
    key: "",
    secret: "",
  });
  const [save, saveState] = useSaveImageAccountMutation();
  const required = account === null || !account.readable ? FIELDS : (["label"] as const);
  const incomplete = required.some((field) => draft[field].trim() === "");

  async function submit(event: FormEvent) {
    event.preventDefault();
    const result = await save({ accountId: account?.account_id ?? null, input: draft });
    if ("data" in result && result.data) {
      onSaved({ account: draft.label.trim(), status: result.data.check });
    }
  }

  return (
    <form onSubmit={(event) => void submit(event)}>
      {FIELDS.map((field) => (
        <label className="settings-field" key={field}>
          <span>{t(`settings.images.account.manage.${field === "label" ? "name" : field}`)}</span>
          <input
            type={field === "key" || field === "secret" ? "password" : "text"}
            autoComplete={field === "key" || field === "secret" ? "new-password" : "off"}
            value={draft[field]}
            onChange={(event) => setDraft({ ...draft, [field]: event.target.value })}
          />
        </label>
      ))}
      {account !== null && <p className="settings-muted">{t("settings.images.account.manage.keep")}</p>}
      <ErrorBanner error={saveState.error} fallbackKey="settings.saveError" className="settings-error" />
      <div className="settings-entry-actions">
        <Button type="submit" disabled={incomplete || saveState.isLoading}>
          {t("settings.images.account.manage.save")}
        </Button>
        <Button variant="ghost" onClick={onCancel}>
          {t("settings.images.account.manage.cancel")}
        </Button>
      </div>
    </form>
  );
}

/** Enters, changes, and checks the Modal accounts. */
export function ImageAccountManager({ data }: { data: ImageAccounts }) {
  const { t } = useTranslation();
  /** The id of the account being changed, "" for a new one. */
  const [editing, setEditing] = useState<string | null>(null);
  const [outcome, setOutcome] = useState<CheckOutcome | null>(null);
  const [check, checkState] = useCheckImageAccountMutation();

  async function runCheck(account: ImageAccount) {
    setOutcome(null);
    const result = await check(account.account_id);
    if ("data" in result && result.data) {
      setOutcome({ account: account.label, status: result.data.status });
    }
  }

  function edit(id: string) {
    setOutcome(null);
    setEditing(id);
  }

  function saved(next: CheckOutcome) {
    setEditing(null);
    setOutcome(next);
  }

  return (
    <>
      <ul className="settings-accounts">
        {data.accounts.map((account) => (
          <li key={account.account_id}>
            <div className="settings-account-row">
              <span>{account.label}</span>
              {!account.editable && (
                <span className="settings-muted">{t("settings.images.account.manage.fromFile")}</span>
              )}
              {!account.readable && (
                <span className="settings-error">{t("settings.images.account.manage.unreadable")}</span>
              )}
              <Button
                variant="ghost"
                aria-label={t("settings.images.account.manage.checkAccount", { account: account.label })}
                disabled={!account.readable || checkState.isLoading}
                onClick={() => void runCheck(account)}
              >
                {t("settings.images.account.manage.check")}
              </Button>
              {account.editable && data.can_edit && (
                <Button
                  variant="ghost"
                  aria-label={t("settings.images.account.manage.editAccount", { account: account.label })}
                  onClick={() => edit(account.account_id)}
                >
                  {t("settings.images.account.manage.edit")}
                </Button>
              )}
            </div>
            {editing === account.account_id && (
              <AccountEditor account={account} onSaved={saved} onCancel={() => setEditing(null)} />
            )}
          </li>
        ))}
      </ul>
      {checkState.isLoading && <p className="settings-muted">{t("settings.images.account.manage.checking")}</p>}
      {outcome && (
        <p className={outcome.status === "valid" ? "settings-muted" : "settings-error"} role="status">
          {t(`settings.images.account.manage.${outcome.status}`, { account: outcome.account })}
        </p>
      )}
      <ErrorBanner error={checkState.error} fallbackKey="settings.saveError" className="settings-error" />
      <p className="settings-muted">{t("settings.images.account.manage.cost")}</p>
      {!data.can_edit && <p className="settings-muted">{t("settings.images.account.manage.noKey")}</p>}
      {editing === "" ? (
        <AccountEditor account={null} onSaved={saved} onCancel={() => setEditing(null)} />
      ) : (
        data.can_edit && (
          <div className="settings-entry-actions">
            <Button variant="ghost" onClick={() => edit("")}>
              {t("settings.images.account.manage.add")}
            </Button>
          </div>
        )
      )}
    </>
  );
}
