// What the last action left at its goal: what a check found, or a refusal.
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { checkSentence, GOAL_ERROR_KEYS } from "@web/features/goals/goalTexts";
import type { GoalFeedback as Feedback } from "@web/features/goals/useGoalActions";

export function Refusal({ error }: { error: unknown }) {
  return (
    <div className="goal-refusal" role="alert">
      <ErrorBanner error={error} knownCodes={GOAL_ERROR_KEYS} fallbackKey="play.goals.errors.generic" />
    </div>
  );
}

export function GoalFeedback({ feedback }: { feedback: Feedback }) {
  // It comes in below the buttons, which may be at the edge of the screen.
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    box.current?.scrollIntoView?.({ block: "nearest" });
  }, [feedback]);
  return (
    <div ref={box}>
      {feedback.result && <CheckResult result={feedback.result} />}
      {Boolean(feedback.error) && <Refusal error={feedback.error} />}
    </div>
  );
}

function CheckResult({ result }: { result: NonNullable<Feedback["result"]> }) {
  const { t } = useTranslation();
  const { outcome, quote, counted } = result;
  return (
    <div className="goal-result" role="status">
      {counted.length > 0 && (
        <>
          <p>{t("play.goals.result.counted")}</p>
          <ul>
            {counted.map((item, index) => (
              <li key={index}>
                {t("play.goals.stages.entry", { name: item.name, turn: item.turn })}
                <blockquote>{t("play.goals.result.quote", { quote: item.quote })}</blockquote>
              </li>
            ))}
          </ul>
        </>
      )}
      <p>{t(checkSentence(outcome, counted.length))}</p>
      {quote && !counted.some((item) => item.quote === quote) && (
        <blockquote>{t("play.goals.result.quote", { quote })}</blockquote>
      )}
    </div>
  );
}
