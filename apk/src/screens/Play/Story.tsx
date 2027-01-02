// The page "Geschichte" of a game: the feed and the composer.
import { useCallback, useLayoutEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useCreateSceneImageMutation } from "@web/api/apiSlice";
import type { StoryTurn } from "@web/api/types";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { placeOpenPrompt, storyPassages } from "@web/features/play/passages";
import { useSceneImages, versionsForTurn } from "@web/features/play/sceneImages";
import { useSceneImagePolling } from "@web/features/play/useSceneImagePolling";
import { ArrowRightIcon } from "@web/icons";
import type { GamePageProps } from "../../ui/gamePage";
import { Composer } from "./Composer";
import { Exchange, OpenTurn } from "./Feed";
import { Lightbox } from "./Lightbox";
import { QuestEndCard } from "./QuestEndCard";
import { useStickToEnd, type ReadingPosition } from "./useStickToEnd";
import "./Play.css";

export function Story({ runId, doc, session, positionRef }: GamePageProps & { positionRef: ReadingPosition }) {
  const { t } = useTranslation();
  const { images, enabled: imagesEnabled, refetch: refetchImages } = useSceneImages(runId);
  useSceneImagePolling(images[0]?.status === "pending", refetchImages);
  const [createImage, createState] = useCreateSceneImageMutation();
  const [openedTurn, setOpenedTurn] = useState<number | null>(null);
  const { feedRef, contentRef, onScroll, stick } = useStickToEnd(positionRef);

  const passages = useMemo(() => storyPassages(doc.game_state.story), [doc.game_state.story]);
  const { continuation, separatePrompt } = placeOpenPrompt(passages, session.openPrompt);
  // The boxes are memoized; these stay the same and read the newest session.
  const latest = useRef(session);
  useLayoutEffect(() => {
    latest.current = session;
  });
  const replayTurn = useCallback((turn: StoryTurn) => latest.current.replayTurn(turn)?.(), []);
  const retryFailed = useCallback(() => latest.current.retryFailed?.(), []);
  const create = useCallback(
    (turn: number) => void createImage({ runId, turnSequence: turn }),
    [createImage, runId],
  );
  const canReplay = doc.game_run.members.length === 1 && !session.turnRunning;
  const creatingTurn = createState.isLoading ? createState.originalArgs?.turnSequence : undefined;
  const opened = openedTurn === null ? [] : versionsForTurn(images, openedTurn);
  // The pictures went away under the open view (removed).
  if (openedTurn !== null && imagesEnabled && opened.length === 0) setOpenedTurn(null);

  if (doc.game_run.status !== "active") {
    return (
      <div className="page draft-page">
        <p>{t("play.draftBanner")}</p>
        <ErrorBanner error={session.startError} fallbackKey="play.startError" className="feed-error" />
        <button type="button" className="app-button app-button--gold" disabled={session.isStarting} onClick={session.startGame}>
          {session.isStarting ? t("play.starting") : t("play.startGame")}
          <ArrowRightIcon aria-hidden="true" />
        </button>
      </div>
    );
  }

  return (
    <>
      <div className="feed" ref={feedRef} onScroll={onScroll}>
        <div className="feed-content" ref={contentRef}>
          {passages.map((passage, index) => {
            const isLast = index === passages.length - 1;
            return (
              <Exchange
                key={passage.sections[0].sequence}
                runId={runId}
                passage={passage}
                images={images}
                imagesEnabled={imagesEnabled}
                creatingTurn={creatingTurn}
                continuation={isLast ? continuation : null}
                canReplay={canReplay}
                canRetry={isLast && continuation !== null && session.retryFailed !== undefined}
                onReplay={replayTurn}
                onRetry={retryFailed}
                onCreateImage={create}
                onOpenImage={setOpenedTurn}
              />
            );
          })}
          {session.endedQuest && (
            <QuestEndCard goal={session.endedQuest} trackingOff={session.trackingOff} controller={session.newQuest} />
          )}
          {separatePrompt && (
            <OpenTurn
              text={separatePrompt.text}
              status={separatePrompt.status}
              error={separatePrompt.error}
              onRetry={session.retryFailed}
            />
          )}
          <ErrorBanner error={createState.error} fallbackKey="play.sceneImage.createError" className="feed-error" />
        </div>
      </div>
      <Composer
        session={session}
        onSend={() => {
          stick();
          void session.submit();
        }}
      />
      {opened.length > 0 && <Lightbox runId={runId} versions={opened} onClose={() => setOpenedTurn(null)} />}
    </>
  );
}
