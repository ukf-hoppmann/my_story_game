import { useTranslation } from "react-i18next";
import { Button } from "@web/components/Button/Button";
import { Screen } from "../../ui/Screen";

export function Start({ notice, onSignIn }: { notice?: "loginFailed" | "expired"; onSignIn: () => void }) {
  const { t } = useTranslation();
  return (
    <Screen actions={<Button onClick={onSignIn}>{t(notice === "loginFailed" ? "common.retry" : "landing.signIn")}</Button>}>
      {notice && <p role="alert">{t(notice === "loginFailed" ? "appHeader.loginFailed" : "app.signInAgain")}</p>}
    </Screen>
  );
}
