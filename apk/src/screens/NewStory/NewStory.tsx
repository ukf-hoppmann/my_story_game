// Placeholder of the way to a new story; this folder and an own file in i18n/
// are all it needs.
import { useTranslation } from "react-i18next";
import { EmptyState } from "../../ui/states";
import { TopBar } from "../../ui/TopBar";

export interface NewStoryProps {
  /** The new story is there; the app opens it in place of these steps. */
  onStarted: (runId: string) => void;
  /** Leaves the steps; the back button does the same on the first one. Later
   *  steps register themselves with `useBackHandler`. */
  onCancel: () => void;
}

export function NewStory(_props: NewStoryProps) {
  const { t } = useTranslation();
  return (
    <main className="page-shell">
      <TopBar title={t("library.newStory")} />
      <div className="page">
        <EmptyState>{t("app.comingSoon")}</EmptyState>
      </div>
    </main>
  );
}
