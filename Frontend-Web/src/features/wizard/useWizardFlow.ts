import { useConfirmRunMutation, useProposeRunMutation, useStartPlaythroughMutation } from "../../api/apiSlice";
import { toQueryError } from "../../api/queryError";
import { useWizardDispatch, useWizardSelector } from "./hooks";
import {
  buildConfirmRequest,
  buildProposeRequest,
  hasCompleteMainQuest,
  hasPlayableCharacter,
  isPlayerNameMissing,
  proposalReceived,
  wizardReset,
} from "./wizardSlice";

/** The way from the wizard's fields to a running story: get a proposal, then
 *  confirm and start it. `onStarted` gets the new run's id; the screen leads
 *  there. The checks say what is still missing. */
export function useWizardFlow({ onStarted }: { onStarted: (runId: string) => void }) {
  const dispatch = useWizardDispatch();
  const wizard = useWizardSelector((state) => state.wizard);
  const [proposeRun, proposeState] = useProposeRunMutation();
  const [confirmRun, confirmState] = useConfirmRunMutation();
  const [startPlaythrough, startState] = useStartPlaythroughMutation();

  async function createProposal() {
    try {
      const proposal = await proposeRun(buildProposeRequest(wizard)).unwrap();
      dispatch(proposalReceived(proposal));
    } catch (error) {
      // A rejection from the mutation itself is already surfaced via
      // proposeError; this only still matters for a synchronous exception
      // thrown before the request was dispatched (e.g. a bug in
      // buildProposeRequest), which `unwrap()` never produces — without this,
      // TASK-030's incident showed such a failure would vanish silently.
      if (!(error instanceof Object && "status" in error)) {
        toQueryError(error, "wizard.handleCreateProposal");
      }
    }
  }

  async function confirmAndStart() {
    try {
      const draft = await confirmRun(buildConfirmRequest(wizard)).unwrap();
      const active = await startPlaythrough(draft.game_run.id).unwrap();
      // The draft has become a story; the next one starts empty. A failure
      // above keeps it, so nothing has to be typed again.
      dispatch(wizardReset());
      onStarted(active.game_run.id);
    } catch (error) {
      // Same reasoning as createProposal: startError already covers the
      // mutations' own rejections.
      if (!(error instanceof Object && "status" in error)) {
        toQueryError(error, "wizard.handleConfirmAndStart");
      }
    }
  }

  const isProposing = proposeState.isLoading;
  const isStarting = confirmState.isLoading || startState.isLoading;
  const hasPlayer = hasPlayableCharacter(wizard);
  const questComplete = hasCompleteMainQuest(wizard);
  const playerNameMissing = isPlayerNameMissing(wizard);

  return {
    createProposal,
    confirmAndStart,
    isProposing,
    isStarting,
    proposeError: proposeState.error,
    /** The refusal of confirming or starting. */
    startError: confirmState.error ?? startState.error,
    hasPlayer,
    questComplete,
    playerNameMissing,
    canProceedFromFigur: wizard.premise.trim().length > 0 && !playerNameMissing,
    canStart: hasPlayer && questComplete && !isProposing && !isStarting,
  };
}
