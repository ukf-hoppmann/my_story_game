import { useSessionQuery } from "../../api/apiSlice";

export type Session =
  | { status: "checking" }
  | { status: "unavailable"; retry: () => void }
  | { status: "anonymous" }
  | { status: "authenticated"; username: string | undefined; admin: boolean };

/**
 * Who is signed in, as the backend says. Never redirects. Asked again when
 * the window gets the focus and after any request was refused, so a tab
 * notices a logout in another one. "unavailable" means the backend did not
 * answer, which is not the same as signed out.
 */
export function useSession(): Session {
  const { data, isError, refetch } = useSessionQuery(undefined, { refetchOnFocus: true });

  if (data === undefined) {
    return isError ? { status: "unavailable", retry: () => void refetch() } : { status: "checking" };
  }
  return data.authenticated
    ? { status: "authenticated", username: data.username ?? undefined, admin: data.is_admin }
    : { status: "anonymous" };
}
