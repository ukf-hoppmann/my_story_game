import { useTranslation } from "react-i18next";
import { useListRunsQuery } from "@web/api/apiSlice";
import type { RunSummary } from "@web/api/types";
import { ArrowRightIcon, ChevronDownIcon, PlusIcon } from "@web/icons";
import { AccountMenuButton } from "../../ui/account";
import { EmptyState, LoadState } from "../../ui/states";
import { playedAt } from "./playedAt";
import "./Library.css";

function meta(run: RunSummary, t: (key: string) => string): string {
  return `${t(`library.status.${run.status}`)} · ${playedAt(run.updated_at, new Date())}`;
}

export function Library({ onOpen, onNewStory }: { onOpen: (runId: string) => void; onNewStory: () => void }) {
  const { t } = useTranslation();
  // Playing does not refresh the list by itself, so it is asked on every visit.
  const { data, error, refetch } = useListRunsQuery(undefined, { refetchOnMountOrArgChange: true });

  const runs = [...(data ?? [])].sort((a, b) => Date.parse(b.updated_at) - Date.parse(a.updated_at));
  const last = runs.find((run) => run.status === "active");
  const groups = [
    { label: "library.activeGroupLabel", empty: "library.noActiveStories", runs: runs.filter((run) => run.status !== "draft" && run !== last) },
    { label: "library.draftsGroupLabel", empty: "library.noDrafts", runs: runs.filter((run) => run.status === "draft") },
  ];

  return (
    <main className="page-shell library">
      <header className="library-head">
        <h1>{t("app.library.title")}</h1>
        <AccountMenuButton />
      </header>

      <div className="library-scroll">
        {!data && <LoadState error={error} onRetry={refetch} fallbackKey="library.loadError" loadingText={t("library.loading")} />}
        {data && Boolean(error) && (
          <LoadState error={error} onRetry={refetch} fallbackKey="library.loadError" />
        )}

        {last && (
          <button type="button" className="library-last" onClick={() => onOpen(last.id)}>
            <span className="library-last-label">{t("app.library.lastPlayed")}</span>
            <span className="library-last-name">{last.name}</span>
            <span>{meta(last, t)}</span>
            <span className="library-last-action">
              {t("app.library.resume")}
              <ArrowRightIcon aria-hidden="true" />
            </span>
          </button>
        )}

        {data &&
          groups.map((group) => {
            // The featured story alone does not make the group "empty".
            if (group.runs.length === 0 && group.label === "library.activeGroupLabel" && last) return null;
            return (
              <section key={group.label}>
                <h2>{t(group.label)}</h2>
                {group.runs.length === 0 && <EmptyState>{t(group.empty)}</EmptyState>}
                {group.runs.map((run) => (
                  <button type="button" className="library-run" key={run.id} onClick={() => onOpen(run.id)}>
                    <span>
                      <span className="library-run-name">{run.name}</span>
                      <span className="library-run-meta">{meta(run, t)}</span>
                    </span>
                    <ChevronDownIcon className="icon-right" aria-hidden="true" />
                  </button>
                ))}
              </section>
            );
          })}
      </div>

      <div className="library-foot">
        <button type="button" className="app-button app-button--gold" onClick={onNewStory}>
          <PlusIcon aria-hidden="true" />
          {t("library.newStory")}
        </button>
      </div>
    </main>
  );
}
