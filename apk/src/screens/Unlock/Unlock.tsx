import { useTranslation } from "react-i18next";
import { Button } from "@web/components/Button/Button";
import { FingerprintIcon } from "../../ui/FingerprintIcon";
import { Screen } from "../../ui/Screen";
import "./Unlock.css";

/** The lock over a stored session: the large button asks again, the other one
 *  starts the normal login instead. */
export function Unlock({
  exchanging,
  loginFailed,
  onUnlock,
  onSignIn,
}: {
  /** The code of a login is being exchanged. */
  exchanging: boolean;
  loginFailed: boolean;
  onUnlock: () => void;
  onSignIn: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Screen
      className="unlock"
      actions={
        !exchanging && (
          <Button variant="ghost" onClick={onSignIn}>
            {t("app.signInWithPassword")}
          </Button>
        )
      }
    >
      <p>{t("app.welcomeBack")}</p>
      <div className="unlock-ask">
        {exchanging ? (
          <p role="status">{t("requireAuth.checking")}</p>
        ) : (
          <>
            <button type="button" className="unlock-button" aria-label={t("app.unlock")} onClick={onUnlock}>
              <FingerprintIcon />
            </button>
            <strong>{t("app.placeFinger")}</strong>
            {loginFailed && <p role="alert">{t("appHeader.loginFailed")}</p>}
          </>
        )}
      </div>
    </Screen>
  );
}
