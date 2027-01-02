// Placeholder. The frame of a game shows the head and the bar around it; this
// folder and an own file in i18n/ are all the page needs.
import { useTranslation } from "react-i18next";
import type { GamePageProps } from "../../ui/gamePage";
import { EmptyState } from "../../ui/states";

export function StorySettingsPage(_props: GamePageProps) {
  const { t } = useTranslation();
  return (
    <div className="page">
      <h2>{t("play.settings.title")}</h2>
      <EmptyState>{t("app.comingSoon")}</EmptyState>
    </div>
  );
}
