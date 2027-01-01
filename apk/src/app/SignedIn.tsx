import { useCallback, useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { useSession, type Session } from "@web/features/session/useSession";
import { Home } from "../screens/Home/Home";
import { Waiting } from "../screens/Waiting/Waiting";
import type { SessionController } from "./sessionController";
import { useOnline } from "./useOnline";
import { useServerWait } from "./useServerWait";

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
  const signOut = () => void controller.signOut();

  // The backend answered: this token belongs to nobody any more.
  useEffect(() => {
    if (session.status === "anonymous") void controller.expire();
  }, [session.status, controller]);

  if (session.status === "authenticated") return <Home username={session.username} onSignOut={signOut} />;
  return <ServerWait session={session} onSignOut={signOut} />;
}
