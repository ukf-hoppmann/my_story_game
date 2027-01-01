import { useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useSession } from "../features/session/useSession";

/** Set by the backend on the page it returns to after a successful login. */
export const SIGNED_IN_MARK = "signed_in";

/**
 * Handles the return from a login. Normally it only tidies the address. If
 * there is no session although the login succeeded, the browser withholds the
 * session cookie; then the Landing page says so, because another login would
 * end the same way.
 */
export function useLoginReturn(): void {
  const { status } = useSession();
  const [searchParams, setSearchParams] = useSearchParams();
  const navigate = useNavigate();
  const returned = searchParams.has(SIGNED_IN_MARK);

  useEffect(() => {
    if (!returned) {
      return;
    }
    if (status === "authenticated") {
      setSearchParams(
        (current) => {
          const remaining = new URLSearchParams(current);
          remaining.delete(SIGNED_IN_MARK);
          return remaining;
        },
        { replace: true },
      );
    } else if (status === "anonymous") {
      void navigate("/?login_error=cookie", { replace: true });
    }
  }, [returned, status, setSearchParams, navigate]);
}
