// What a page shows while its data is not there: loading, a starting backend,
// a failure, or nothing to show.
import { useCallback, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { isServerDown } from "./serverDown";
import { useOnline } from "./useOnline";
import { useServerWait } from "./useServerWait";
import "./ui.css";

export function EmptyState({ children }: { children: ReactNode }) {
  return <p className="state-text">{children}</p>;
}

/**
 * Loading, or after a failure: why, with "Erneut versuchen". While the backend
 * does not answer it says "Server startet …" and asks again by itself. Keep it
 * mounted as long as the data is missing, also while asking again.
 */
export function LoadState({
  error,
  onRetry,
  fallbackKey,
  loadingText,
}: {
  error: unknown;
  /** Must keep working across renders; it is read when asking. */
  onRetry: () => void;
  fallbackKey: string;
  loadingText?: string;
}) {
  const { t } = useTranslation();
  const online = useOnline();
  // An error goes away while it is asked again; the last one stays meant.
  const [lastError, setLastError] = useState<unknown>(error);
  if (error && error !== lastError) setLastError(error);

  const retry = useRef(onRetry);
  useLayoutEffect(() => {
    retry.current = onRetry;
  });
  const ask = useCallback(() => retry.current(), []);
  const down = isServerDown(lastError);
  const { view, restart } = useServerWait(online && down, down ? ask : undefined);

  if (!lastError) {
    return (
      <p className="state-text" role="status">
        {loadingText ?? t("app.loading")}
      </p>
    );
  }
  const waiting = down && online && view !== "unreachable";
  return (
    <div className="state">
      {waiting ? (
        <p className="state-text" role="status">
          {view === "checking" ? (loadingText ?? t("app.loading")) : t("app.serverStarting")}
        </p>
      ) : (
        <>
          <div className="state-text" role="alert">
            {!online ? (
              <p>{t("app.offline")}</p>
            ) : down ? (
              <p>{t("requireAuth.unavailable")}</p>
            ) : (
              <ErrorBanner error={lastError} fallbackKey={fallbackKey} />
            )}
          </div>
          <button type="button" className="app-button" onClick={down ? restart : onRetry}>
            {t("common.retry")}
          </button>
        </>
      )}
    </div>
  );
}
