import { useId } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "../Button/Button";
import { ErrorBanner } from "../ErrorBanner/ErrorBanner";
import { MainQuestFields } from "../MainQuestFields/MainQuestFields";
import { hasQuestTexts } from "../MainQuestFields/questTexts";
import type { MainQuest } from "../../api/types";
import "./NewMainQuest.css";

/** What the component needs of `useNewMainQuest` (features/goals), which
 *  components may not import. */
export interface NewMainQuestController {
  quest: MainQuest | null;
  pending: "propose" | "start" | null;
  error: unknown;
  propose: () => void;
  change: (patch: Partial<MainQuest>) => void;
  cancel: () => void;
  start: () => void;
}

const ERROR_KEYS: Record<string, string> = {
  turn_in_progress: "play.goals.errors.turnInProgress",
  revision_conflict: "play.goals.errors.revisionConflict",
  quests_disabled: "play.goals.errors.questsDisabled",
  main_quest_already_open: "play.goals.errors.mainQuestOpen",
  world_tracking_disabled: "play.newQuest.locked.trackingOff",
  story_model_unavailable: "play.goals.errors.modelUnavailable",
  goal_stages_invalid: "play.goals.errors.stagesInvalid",
};

/** From „Neue Hauptquest starten“ to the started quest: asks for a proposal,
 *  shows it open to change, and starts, replaces or drops it. `lock` says why
 *  nothing can be started; `lockedBy` names a hint that already says it. */
export function NewMainQuest({
  controller,
  lock,
  lockedBy,
}: {
  controller: NewMainQuestController;
  lock?: string;
  lockedBy?: string;
}) {
  const { t } = useTranslation();
  const id = useId();
  const { quest, pending, error } = controller;
  const lockHint = lock ? (lockedBy ?? `${id}-lock`) : undefined;
  const incomplete = quest !== null && !hasQuestTexts(quest);
  const busy = pending !== null || lock !== undefined;

  return (
    <div className="new-quest">
      {quest && (
        <>
          <MainQuestFields
            quest={quest}
            onTextChange={(field, value) => controller.change({ [field]: value })}
            onStagesChange={(stages) => controller.change({ stages })}
          />
          {incomplete && (
            <p id={`${id}-missing`} className="new-quest-hint">
              {t("wizard.mainQuest.textMissing")}
            </p>
          )}
        </>
      )}
      {pending === "propose" && (
        <p className="new-quest-hint" role="status">
          {t("play.newQuest.thinking")}
        </p>
      )}
      <div className="new-quest-actions">
        {quest ? (
          <>
            <Button
              disabled={busy || incomplete}
              aria-describedby={incomplete ? `${id}-missing` : lockHint}
              onClick={controller.start}
            >
              {t("play.newQuest.confirm")}
            </Button>
            <Button variant="ghost" disabled={busy} aria-describedby={lockHint} onClick={controller.propose}>
              {t("play.newQuest.another")}
            </Button>
            <Button variant="ghost" disabled={pending === "start"} onClick={controller.cancel}>
              {t("common.cancel")}
            </Button>
          </>
        ) : (
          <Button disabled={busy} aria-describedby={lockHint} onClick={controller.propose}>
            {t("play.newQuest.start")}
          </Button>
        )}
      </div>
      {lock && !lockedBy && (
        <p id={lockHint} className="new-quest-hint">
          {t(lock)}
        </p>
      )}
      {Boolean(error) && (
        <div className="new-quest-error" role="alert">
          <ErrorBanner error={error} knownCodes={ERROR_KEYS} fallbackKey="play.newQuest.error" />
        </div>
      )}
    </div>
  );
}
