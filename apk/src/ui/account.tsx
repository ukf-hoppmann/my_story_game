// The menu of the signed-in user: name, text size, version, sign out. The
// library and the frame of a game open it.
import { useContext, useState } from "react";
import { useTranslation } from "react-i18next";
import { useBackendVersionQuery } from "@web/api/apiSlice";
import { MenuIcon, SignOutIcon } from "@web/icons";
import { TEXT_SIZES } from "@web/utils/textSize";
import { AccountContext } from "./accountContext";
import { Sheet } from "./Sheet";
import { useTextSize } from "./textSize";
import "./ui.css";

function TextSizeChoice() {
  const { t } = useTranslation();
  const [size, choose] = useTextSize();
  return (
    <div className="text-sizes" role="group" aria-label={t("appHeader.textSize.label")}>
      {TEXT_SIZES.map((option) => (
        <button key={option} type="button" aria-pressed={option === size} onClick={() => choose(option)}>
          {t(`appHeader.textSize.${option}`)}
        </button>
      ))}
    </div>
  );
}

function Version({ appVersion }: { appVersion: string }) {
  const { t } = useTranslation();
  const { data: backend } = useBackendVersionQuery();
  return (
    <p className="sheet-version">
      {backend ? t("app.versionWithBackend", { app: appVersion, backend }) : t("app.version", { app: appVersion })}
    </p>
  );
}

export function AccountMenuButton() {
  const { t } = useTranslation();
  const account = useContext(AccountContext);
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className="icon-button" aria-label={t("appHeader.menu")} onClick={() => setOpen(true)}>
        <MenuIcon aria-hidden="true" />
      </button>
      {open && (
        <Sheet title={account.username ?? t("app.signedIn")} onClose={() => setOpen(false)}>
          <p className="sheet-label">{t("appHeader.textSize.label")}</p>
          <TextSizeChoice />
          <button type="button" className="app-button" onClick={account.signOut}>
            <SignOutIcon aria-hidden="true" />
            {t("appHeader.signOut")}
          </button>
          <Version appVersion={account.appVersion} />
        </Sheet>
      )}
    </>
  );
}

/** "Aa" in the head of a game. */
export function TextSizeButton() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        className="icon-button text-size-button"
        aria-label={t("appHeader.textSize.label")}
        onClick={() => setOpen(true)}
      >
        Aa
      </button>
      {open && (
        <Sheet title={t("appHeader.textSize.label")} onClose={() => setOpen(false)}>
          <TextSizeChoice />
        </Sheet>
      )}
    </>
  );
}
