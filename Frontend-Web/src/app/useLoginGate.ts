import { useEffect, useRef, useState } from "react";
import { login } from "../api/auth";
import { useSession, type Session } from "./useSession";

/** "signed-out" means the session ended while the page was open. */
export type LoginGate = Session | { status: "signed-out" };

/**
 * The session for a page that needs one. Opening such a page signed out leads
 * straight to the login. A session that ends while the page is open does not:
 * nobody asked for a login then.
 */
export function useLoginGate(): LoginGate {
  const session = useSession();
  const [wasSignedIn, setWasSignedIn] = useState(false);
  const loginStarted = useRef(false);
  const { status } = session;

  if (status === "authenticated" && !wasSignedIn) {
    setWasSignedIn(true);
  }

  useEffect(() => {
    if (status === "anonymous" && !wasSignedIn && !loginStarted.current) {
      loginStarted.current = true;
      // Replaces this page in the history, so "back" does not start the login again.
      login((url) => window.location.replace(url));
    }
  }, [status, wasSignedIn]);

  return status === "anonymous" && wasSignedIn ? { status: "signed-out" } : session;
}
