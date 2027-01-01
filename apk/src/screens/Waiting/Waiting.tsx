import { useTranslation } from "react-i18next";
import { Button } from "@web/components/Button/Button";
import { Screen } from "../../ui/Screen";

/** Something is not there yet: what, and where it helps, a way on. */
export function Waiting({ message, onRetry, onSignOut }: { message: string; onRetry?: () => void; onSignOut?: () => void }) {
  const { t } = useTranslation();
  return (
    <Screen
      actions={
        <>
          {onRetry && <Button onClick={onRetry}>{t("common.retry")}</Button>}
          {onSignOut && (
            <Button variant="ghost" onClick={onSignOut}>
              {t("appHeader.signOut")}
            </Button>
          )}
        </>
      }
    >
      <p role="status">{message}</p>
    </Screen>
  );
}
