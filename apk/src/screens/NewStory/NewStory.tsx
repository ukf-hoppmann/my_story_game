// The four steps to a new story. The draft lives in the store, so it is still
// there after leaving; the flow itself is the website's `useWizardFlow`.
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { usePromptProfileCatalogQuery } from "@web/api/apiSlice";
import { ErrorBanner } from "@web/components/ErrorBanner/ErrorBanner";
import { useWizardDispatch, useWizardSelector } from "@web/features/wizard/hooks";
import { useCatalogDefaults } from "@web/features/wizard/useCatalogDefaults";
import { useWizardFlow } from "@web/features/wizard/useWizardFlow";
import { stepChanged, wizardReset, type WizardStep } from "@web/features/wizard/wizardSlice";
import { ArrowRightIcon } from "@web/icons";
import { useBackHandler } from "../../ui/back";
import { ChoiceSheet } from "../../ui/Sheet";
import { LoadState } from "../../ui/states";
import { TopBar } from "../../ui/TopBar";
import { CharacterStep } from "./CharacterStep";
import { DetailPage, type Detail } from "./DetailPage";
import { isDraftStarted } from "./draft";
import { ActionBar } from "./parts";
import { ReviewStep } from "./ReviewStep";
import { StyleStep } from "./StyleStep";
import { WorldStep } from "./WorldStep";
import "./NewStory.css";

export interface NewStoryProps {
  /** The new story is there; the app opens it in place of these steps. */
  onStarted: (runId: string) => void;
  /** Leaves the steps; the back button does the same on the first one. Later
   *  steps register themselves with `useBackHandler`. */
  onCancel: () => void;
}

const STEPS: WizardStep[] = ["welt", "figur", "stil", "review"];

export function NewStory({ onStarted, onCancel }: NewStoryProps) {
  const { t } = useTranslation();
  const dispatch = useWizardDispatch();
  const wizard = useWizardSelector((state) => state.wizard);
  const { data: catalog, error: catalogError, refetch } = usePromptProfileCatalogQuery();
  useCatalogDefaults(catalog);
  const flow = useWizardFlow({ onStarted });
  const [detail, setDetail] = useState<Detail | null>(null);
  const [leaving, setLeaving] = useState(false);
  const [customOpen, setCustomOpen] = useState(false);

  const step: WizardStep = wizard.step === "review" && !wizard.proposal ? "stil" : wizard.step;
  const position = STEPS.indexOf(step);
  const busy = flow.isProposing || flow.isStarting;
  const go = (next: WizardStep) => dispatch(stepChanged(next));

  useBackHandler(() => {
    // A running request would end in a draft nobody looks at; it is waited for.
    if (busy) return;
    if (detail) setDetail(null);
    else if (position > 0) go(STEPS[position - 1]);
    else if (isDraftStarted(wizard, catalog)) setLeaving(true);
    else onCancel();
  });

  function reason(text: string | false) {
    return text && <p className="new-reason">{text}</p>;
  }

  function progress() {
    if (!busy) return null;
    return (
      <p className="new-busy" role="status">
        {t(flow.isStarting ? "wizard.creatingStory" : "wizard.creatingProposal")} {t("app.newStory.takesAWhile")}
      </p>
    );
  }

  const proposeError = <ErrorBanner error={flow.proposeError} fallbackKey="wizard.proposeError" className="new-reason" />;
  const next = (to: WizardStep, disabled = false) => (
    <button type="button" className="app-button app-button--gold" disabled={disabled} onClick={() => go(to)}>
      {t("common.next")}
      <ArrowRightIcon aria-hidden="true" />
    </button>
  );

  function actions() {
    if (step === "welt") return <ActionBar>{next("figur", !catalog)}</ActionBar>;
    if (step === "figur") {
      const missing = flow.playerNameMissing
        ? t("wizard.playerNameMissing")
        : !flow.canProceedFromFigur && t("app.newStory.premiseMissing");
      return <ActionBar reason={reason(missing)}>{next("stil", !flow.canProceedFromFigur)}</ActionBar>;
    }
    if (step === "stil") {
      return (
        <ActionBar reason={progress() ?? proposeError}>
          <button type="button" className="app-button app-button--gold" disabled={busy || !catalog} onClick={flow.createProposal}>
            {t(flow.isProposing ? "wizard.creatingProposal" : "wizard.createProposal")}
            <ArrowRightIcon aria-hidden="true" />
          </button>
        </ActionBar>
      );
    }
    return (
      <ActionBar
        reason={
          progress() ?? (
            <>
              {reason(!flow.hasPlayer && t("wizard.noPlayerSelected"))}
              {reason(!flow.questComplete && t("wizard.mainQuest.textMissing"))}
              <ErrorBanner error={flow.startError} fallbackKey="wizard.startError" className="new-reason" />
              {proposeError}
            </>
          )
        }
      >
        <button type="button" className="app-button new-again" disabled={busy} onClick={flow.createProposal}>
          {t("wizard.regenerate")}
        </button>
        <button type="button" className="app-button app-button--gold" disabled={!flow.canStart} onClick={flow.confirmAndStart}>
          {t("app.newStory.begin")}
          <ArrowRightIcon aria-hidden="true" />
        </button>
      </ActionBar>
    );
  }

  const title = step === "review" ? t("app.newStory.proposal") : t(`wizard.stepTitles.${step}`);

  return (
    <main className="page-shell new-story">
      <div className="new-step" inert={detail !== null}>
        <TopBar title={title}>
          <span className="new-position">{t("app.newStory.stepOf", { step: position + 1 })}</span>
        </TopBar>
        <div className="new-progress" aria-hidden="true">
          {STEPS.map((name, index) => (
            <span key={name} className={index <= position ? "done" : undefined} />
          ))}
        </div>
        {/* Keyed, so each step starts at its top. */}
        <div key={step} className="page new-body" inert={busy}>
          {!catalog ? (
            <LoadState error={catalogError} onRetry={refetch} fallbackKey="wizard.catalogError" loadingText={t("wizard.loadingOptions")} />
          ) : step === "welt" ? (
            <WorldStep catalog={catalog} />
          ) : step === "figur" ? (
            <CharacterStep catalog={catalog} onOpenProfile={() => setDetail({ kind: "profile" })} />
          ) : step === "stil" ? (
            <StyleStep catalog={catalog} customOpen={customOpen} onToggleCustom={() => setCustomOpen((open) => !open)} />
          ) : (
            <ReviewStep
              onEditQuest={() => setDetail({ kind: "quest" })}
              onEditCharacter={(entityId) => setDetail({ kind: "character", entityId })}
            />
          )}
        </div>
        {actions()}
      </div>
      {detail && <DetailPage detail={detail} onClose={() => setDetail(null)} />}
      {leaving && (
        <ChoiceSheet
          title={t("app.newStory.leaveTitle")}
          choices={[
            { value: "keep", label: t("app.newStory.leaveKeep"), hint: t("app.newStory.leaveKeepHint") },
            { value: "discard", label: t("app.newStory.leaveDiscard"), hint: t("app.newStory.leaveDiscardHint") },
          ]}
          onPick={(value) => {
            if (value === "discard") dispatch(wizardReset());
            onCancel();
          }}
          onClose={() => setLeaving(false)}
        />
      )}
    </main>
  );
}
