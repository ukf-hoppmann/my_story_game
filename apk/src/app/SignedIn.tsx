import { useCallback, useEffect, useMemo, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useSession, type Session } from "@web/features/session/useSession";
import { Waiting } from "../screens/Waiting/Waiting";
import { AccountContext } from "../ui/accountContext";
import { APK_VERSION } from "./appVersion";
import { Navigation } from "./Navigation";
import type { SessionController } from "./sessionController";
import { useOnline } from "../ui/useOnline";
import { useServerWait } from "../ui/useServerWait";

function ServerWait({ session, onSignOut }: { session: Session; onSignOut: () => void }) {
  const { t } = useTranslation();
  const online = useOnline();
  const retry = useRef<() => void>(undefined);
  const unavailable = session.status === "unavailable";
  useEffect(() => {
    if (session.status === "unavailable") retry.current = session.retry;
  });
  const ask = useCallback(() => retry.current?.(), []);
  const { view, restart } = useServerWait(online, unavailable ? ask : undefined);

  const message = {
    offline: "app.offline",
    checking: "requireAuth.checking",
    starting: "app.serverStarting",
    unreachable: "requireAuth.unavailable",
  }[view];
  return (
    <Waiting
      message={t(message)}
      onRetry={view === "offline" || view === "unreachable" ? restart : undefined}
      onSignOut={view === "unreachable" || view === "offline" ? onSignOut : undefined}
    />
  );
}

export function SignedIn({ controller }: { controller: SessionController }) {
  const session = useSession();
  const signOut = useCallback(() => void controller.signOut(), [controller]);
  const username = session.status === "authenticated" ? session.username : undefined;
  const account = useMemo(() => ({ username, appVersion: APK_VERSION, signOut }), [username, signOut]);

  // The backend answered: this token belongs to nobody any more.
  useEffect(() => {
    if (session.status === "anonymous") void controller.expire();
  }, [session.status, controller]);

  if (session.status === "authenticated") {
    return (
      <AccountContext.Provider value={account}>
        <Navigation />
      </AccountContext.Provider>
    );
  }
  return <ServerWait session={session} onSignOut={signOut} />;
}
