import { Navigate, Outlet } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/Button/Button";
import { useLoginGate } from "./useLoginGate";

/**
 * Layout route for pages that need a signed-in user. Opened without a session
 * it leads to the login and back to the page; when the session ends meanwhile
 * (logout in another tab, expiry) it leads to the Landing page, which stays
 * outside this gate.
 */
export function RequireAuth() {
  const { t } = useTranslation();
  const session = useLoginGate();

  if (session.status === "authenticated") {
    return <Outlet />;
  }

  if (session.status === "signed-out") {
    return <Navigate to="/" replace />;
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

  // "checking", or "anonymous" while the browser leaves for the login.
  return (
    <div style={{ padding: 40, color: "var(--text-muted)", fontFamily: "var(--font-ui)" }}>
      {t("requireAuth.checking")}
    </div>
  );
}
