import { Outlet } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { login } from "../api/auth";
import { Button } from "../components/Button/Button";
import { SignInIcon } from "../icons";
import { useSession } from "./useSession";

/**
 * Layout route for pages that need a signed-in user. Without a session it
 * says so and offers the login; it never redirects on its own. The Landing
 * page ("/") stays outside this gate.
 */
export function RequireAuth() {
  const { t } = useTranslation();
  const session = useSession();

  if (session.status === "authenticated") {
    return <Outlet />;
  }

  if (session.status === "checking") {
    return (
      <div style={{ padding: 40, color: "var(--text-muted)", fontFamily: "var(--font-ui)" }}>
        {t("requireAuth.checking")}
      </div>
    );
  }

  if (session.status === "unavailable") {
    return (
      <div style={{ padding: 40, color: "var(--wine-bright)", fontFamily: "var(--font-ui)" }}>
        <p style={{ marginBottom: 16 }}>{t("requireAuth.unavailable")}</p>
        <Button variant="ghost" onClick={session.retry}>
          {t("common.retry")}
        </Button>
      </div>
    );
  }

  return (
    <div style={{ padding: 40, fontFamily: "var(--font-ui)" }}>
      <p style={{ marginBottom: 16 }}>{t("requireAuth.signedOut")}</p>
      <Button icon={<SignInIcon />} onClick={() => login()}>
        {t("requireAuth.signIn")}
      </Button>
    </div>
  );
}
