/**
 * Leaving the page for login and logout. The backend signs the user in at
 * the identity provider and keeps the session; the browser only has a cookie
 * scripts cannot read. Who is signed in: `useSessionQuery` in `apiSlice.ts`.
 */
import { API_BASE_URL } from "./client";

const openPage = (url: string) => window.location.assign(url);

/** Opens the login and comes back to the current page afterwards. */
export function login(open: (url: string) => void = openPage): void {
  const { pathname, search } = window.location;
  // The start page may still carry the note of a failed login.
  const returnTo = pathname === "/" ? "/" : pathname + search;
  open(`${API_BASE_URL}/api/v1/auth/login?return_to=${encodeURIComponent(returnTo)}`);
}

/** Leaves for the provider's own logout, after the backend ended the session. */
export function leaveAfterLogout(logoutUrl: string, open: (url: string) => void = openPage): void {
  open(logoutUrl);
}
