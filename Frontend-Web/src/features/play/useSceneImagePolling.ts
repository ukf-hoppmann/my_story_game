import { useEffect } from "react";

const POLL_MS = 2000;

/** Calls `refetch` every 2 s while an image is `pending`. */
export function useSceneImagePolling(pending: boolean, refetch: () => unknown) {
  useEffect(() => {
    if (!pending) {
      return;
    }
    const timer = setInterval(() => void refetch(), POLL_MS);
    return () => clearInterval(timer);
  }, [pending, refetch]);
}
