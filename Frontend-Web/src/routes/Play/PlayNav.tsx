import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { BookIcon, GlobeIcon, ScrollIcon, SlidersIcon, TargetIcon } from "../../icons";

export type PlayTab = "story" | "world" | "chronicle" | "settings";

/** One entry of the rail, operable by click, Enter, and Space. */
function NavItem({
  active,
  icon,
  onSelect,
  children,
}: {
  active: boolean;
  icon: ReactNode;
  onSelect: () => void;
  children: ReactNode;
}) {
  return (
    <div
      className={`play-nav-item${active ? " play-nav-item--active" : ""}`}
      onClick={onSelect}
      role="button"
      tabIndex={0}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          onSelect();
        }
      }}
    >
      {icon}
      {children}
    </div>
  );
}

/** The navigation of the play screen; „Ziele“ has no function yet. */
export function PlayNav({
  activeTab,
  onSelect,
  showSettings,
  showGoals,
}: {
  activeTab: PlayTab;
  onSelect: (tab: PlayTab) => void;
  /** Only a running game has settings to change. */
  showSettings: boolean;
  /** A game without quests has no goals. */
  showGoals: boolean;
}) {
  const { t } = useTranslation();
  const item = (tab: PlayTab, icon: ReactNode, label: string) => (
    <NavItem active={activeTab === tab} icon={icon} onSelect={() => onSelect(tab)}>
      {label}
    </NavItem>
  );

  return (
    <nav className="play-nav">
      {item("story", <BookIcon />, t("play.nav.story"))}
      {item("world", <GlobeIcon />, t("play.nav.world"))}
      {showGoals && (
        <div className="play-nav-item">
          <TargetIcon />
          {t("play.nav.goals")}
        </div>
      )}
      {item("chronicle", <ScrollIcon />, t("play.nav.chronicle"))}
      {showSettings && item("settings", <SlidersIcon />, t("play.nav.settings"))}
    </nav>
  );
}
