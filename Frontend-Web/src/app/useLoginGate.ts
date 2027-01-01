import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { login } from "../api/auth";
import { SIGNED_IN_MARK } from "./useLoginReturn";
import { useSession, type Session } from "../features/session/useSession";

/** "signed-out" means the session ended while the page was open. */
export type LoginGate = Session | { status: "signed-out" };

/**
 * The session for a page that needs one. Opening such a page signed out leads
 * straight to the login. A session that ends while the page is open does not:
 * nobody asked for a login then. Right after a login it does not lead there
 * again either, see `useLoginReturn`.
 */
export function useLoginGate(): LoginGate {
  const session = useSession();
  const [searchParams] = useSearchParams();
  const returned = searchParams.has(SIGNED_IN_MARK);
  const [wasSignedIn, setWasSignedIn] = useState(false);
  const loginStarted = useRef(false);
  const { status } = session;

  if (status === "authenticated" && !wasSignedIn) {
    setWasSignedIn(true);
  }

  useEffect(() => {
    if (status === "anonymous" && !wasSignedIn && !returned && !loginStarted.current) {
      loginStarted.current = true;
      // Replaces this page in the history, so "back" does not start the login again.
      login((url) => window.location.replace(url));
    }
  }, [status, wasSignedIn, returned]);

  return status === "anonymous" && wasSignedIn ? { status: "signed-out" } : session;
}
