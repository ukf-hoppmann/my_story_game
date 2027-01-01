import { useTranslation } from "react-i18next";
import { Button } from "@web/components/Button/Button";
import { Screen } from "../../ui/Screen";

/** Placeholder for the signed-in part until the library exists. */
export function Home({ username, onSignOut }: { username: string | undefined; onSignOut: () => void }) {
  const { t } = useTranslation();
  return (
    <Screen
      actions={
        <Button variant="ghost" onClick={onSignOut}>
          {t("appHeader.signOut")}
        </Button>
      }
    >
      <p>{username ? t("app.signedInAs", { username }) : t("app.signedIn")}</p>
    </Screen>
  );
}
