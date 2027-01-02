import { useCallback, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { TEXT_SIZES } from "../../utils/textSize";
import { useTextSize } from "../../app/useTextSize";
import { useDismiss } from "../../components/AppHeader/useDismiss";
import { Chip } from "../../components/Chip/Chip";
import "./TextSizeMenu.css";

/** The "Aa" button of the header: chooses the text size of every page. */
export function TextSizeMenu() {
  const { t } = useTranslation();
  const [size, chooseSize] = useTextSize();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  const close = useCallback(() => setOpen(false), []);
  useDismiss(open, rootRef, close);

  return (
    <div className="header-menu" ref={rootRef}>
      <button
        type="button"
        className="header-menu-toggle"
        aria-label={t("appHeader.textSize.label")}
        title={t("appHeader.textSize.label")}
        aria-haspopup="true"
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
      >
        <span aria-hidden="true">Aa</span>
      </button>
      {open && (
        <div className="header-menu-panel text-size-panel" role="group" aria-label={t("appHeader.textSize.label")}>
          {TEXT_SIZES.map((option) => (
            <Chip key={option} selected={option === size} onClick={() => chooseSize(option)}>
              {t(`appHeader.textSize.${option}`)}
            </Chip>
          ))}
        </div>
      )}
    </div>
  );
}
