import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { BookIcon } from "@web/icons";
import "./Screen.css";

/** A page with the app's sign and name in the middle and its actions at the
 *  bottom, clear of the system bars. */
export function Screen({ children, actions, className }: { children?: ReactNode; actions?: ReactNode; className?: string }) {
  const { t } = useTranslation();
  return (
    <main className={className ? `screen ${className}` : "screen"}>
      <div className="screen-content">
        <span className="screen-sign">
          <BookIcon />
        </span>
        <h1>{t("app.name")}</h1>
        {children}
      </div>
      <div className="screen-actions">{actions}</div>
    </main>
  );
}
