import { Outlet, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useEndSessionMutation } from "../../api/apiSlice";
import { leaveAfterLogout, login } from "../../api/auth";
import { useSession } from "../../app/useSession";
import { AppHeader } from "../../components/AppHeader/AppHeader";
import { HeaderMenu } from "../../components/AppHeader/HeaderMenu";
import { Button } from "../../components/Button/Button";
import { ErrorBanner } from "../../components/ErrorBanner/ErrorBanner";
import { SignInIcon, SignOutIcon } from "../../icons";
import { TextSizeMenu } from "./TextSizeMenu";
import "./AppShell.css";

/**
 * Root layout route wrapping every page, including Landing (which sits
 * outside `RequireAuth`). Keeps `AppHeader` persistently visible so there is
 * always a way back to Landing, independent of the current route or the
 * auth-gate status of its children.
 *
 * The header's right side follows the session: anonymous visitors get
 * "Anmelden", the only way a login starts; signed-in users get the navigation
 * menu and "Abmelden". Below the header it tells when a login (reported by
 * the backend as `?login_error=1`) or a logout failed.
 */
export function AppShell() {
  const { t } = useTranslation();
  const session = useSession();
  const [searchParams] = useSearchParams();
  const [endSession, { error: logoutError }] = useEndSessionMutation();
  const loginFailed = session.status === "anonymous" && searchParams.has("login_error");

  async function signOut() {
    const result = await endSession();
    if (result.data !== undefined) {
      leaveAfterLogout(result.data);
    }
  }

  return (
    <div className="app-shell">
      <AppHeader
        right={
          <>
            <TextSizeMenu />
            {session.status === "anonymous" ? (
              <Button variant="ghost" icon={<SignInIcon />} onClick={() => login()}>
                {t("landing.signIn")}
              </Button>
            ) : session.status === "authenticated" ? (
              <>
                <HeaderMenu username={session.username} admin={session.admin} />
                <Button variant="ghost" icon={<SignOutIcon />} onClick={() => void signOut()}>
                  {t("appHeader.signOut")}
                </Button>
              </>
            ) : session.status === "unavailable" ? (
              <Button variant="ghost" onClick={session.retry}>
                {t("appHeader.sessionUnavailable")}
              </Button>
            ) : null}
          </>
        }
      />
      {loginFailed && (
        <p className="app-shell-notice" role="alert">
          {t("appHeader.loginFailed")}
        </p>
      )}
      <ErrorBanner
        error={logoutError}
        fallbackKey="appHeader.logoutFailed"
        className="app-shell-notice"
      />
      <div className="app-content">
        <Outlet />
      </div>
    </div>
  );
}
