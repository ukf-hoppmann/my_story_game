import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { ChevronDownIcon } from "@web/icons";
import { useGoBack } from "./back";
import "./ui.css";

/** The head of a page below the library: back, title, and buttons. */
export function TopBar({
  title,
  subtitle,
  back = true,
  children,
}: {
  title: string;
  subtitle?: string;
  /** Not where the bar at the side holds the way back. */
  back?: boolean;
  children?: ReactNode;
}) {
  const { t } = useTranslation();
  const goBack = useGoBack();
  return (
    <header className="top-bar">
      {back && (
        <button type="button" className="icon-button" aria-label={t("common.back")} onClick={goBack}>
          <ChevronDownIcon className="icon-left" aria-hidden="true" />
        </button>
      )}
      <div className="top-bar-title">
        <h1>{title}</h1>
        {subtitle && <div>{subtitle}</div>}
      </div>
      {children}
    </header>
  );
}
