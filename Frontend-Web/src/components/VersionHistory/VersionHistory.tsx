import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { formatDateTime } from "../../utils/formatDateTime";
import { ErrorBanner } from "../ErrorBanner/ErrorBanner";
import "../../styles/settingsText.css";
import "./VersionHistory.css";

/** What a stored version of a setting must offer to be listed. */
export interface HistoryVersion {
  version_id: string;
  created_at: string;
  /** `null` for a version the system wrote. */
  created_by: string | null;
  is_active: boolean;
  /** Where the version came from; not every kind of setting records it. */
  source?: string;
}

export interface VersionHistoryProps<Version extends HistoryVersion> {
  /** `undefined` as long as nothing has been loaded. */
  versions: Version[] | undefined;
  isLoading: boolean;
  error: unknown;
  /** The line below date and editor that says what the version contains. */
  renderText: (version: Version) => ReactNode;
}

/** The stored versions of one setting, in the order given. */
export function VersionHistory<Version extends HistoryVersion>({
  versions,
  isLoading,
  error,
  renderText,
}: VersionHistoryProps<Version>) {
  const { t } = useTranslation();

  return (
    <div className="settings-history">
      {isLoading && <p className="settings-muted">{t("settings.historyLoading")}</p>}
      <ErrorBanner error={error} fallbackKey="settings.historyError" className="settings-error" />
      {versions && (
        <ul>
          {versions.map((version) => (
            <li key={version.version_id} className="settings-history-item">
              <div className="settings-history-meta">
                {version.source && (
                  <span className="settings-badge">{t(`settings.source.${version.source}`)}</span>
                )}
                <span>{formatDateTime(version.created_at)}</span>
                <span>{version.created_by ?? t("settings.system")}</span>
                {version.is_active && (
                  <span className="settings-badge settings-badge--active">{t("settings.active")}</span>
                )}
              </div>
              <p className="settings-history-text">{renderText(version)}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
