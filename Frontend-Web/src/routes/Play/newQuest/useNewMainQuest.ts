import { useRef, useState } from "react";
import { useProposeMainQuestMutation, useStartMainQuestMutation } from "../../../api/apiSlice";
import type { MainQuest } from "../../../api/types";
import { withTitle } from "./questModel";

export interface NewMainQuestState {
  /** The proposal as the player has changed it; `null` while there is none. */
  quest: MainQuest | null;
  pending: "propose" | "start" | null;
  error: unknown;
  /** Asks for a proposal; with one already there, for another. */
  propose: () => void;
  change: (patch: Partial<MainQuest>) => void;
  cancel: () => void;
  start: () => void;
}

interface Proposal {
  quest: MainQuest;
  /** As the model gave them, so it does not propose them again. */
  titles: string[];
  /** The state of the game it was made for. */
  revision: number;
}

/** Propose, change and start a new main quest of the run at `revision`. A
 *  proposal belongs to that state: it goes once the game moves on. */
export function useNewMainQuest({ runId, revision }: { runId: string; revision: number }): NewMainQuestState {
  const [askForProposal] = useProposeMainQuestMutation();
  const [startQuest] = useStartMainQuestMutation();
  const [proposal, setProposal] = useState<Proposal | null>(null);
  const [running, setRunning] = useState<{ action: "propose" | "start"; revision: number } | null>(null);
  const [refused, setRefused] = useState<{ error: unknown; revision?: number } | null>(null);
  // Only the answer to the latest request counts; cancelling outdates it too.
  const latest = useRef(0);

  const current = proposal?.revision === revision ? proposal : null;
  const pending = running?.revision === revision ? running.action : null;
  const outdated = refused?.revision !== undefined && revision > refused.revision;

  // A conflict reloads the game, which moves the revision; its reason stays.
  const refusal = (error: { code?: string }) => ({
    error,
    ...(error.code !== "revision_conflict" && { revision }),
  });

  async function propose() {
    const request = ++latest.current;
    const titles = current?.titles ?? [];
    setRefused(null);
    setRunning({ action: "propose", revision });
    const response = await askForProposal({ runId, baseRevision: revision, rejectedTitles: titles });
    if (request !== latest.current) {
      return;
    }
    setRunning(null);
    if (response.error) {
      setRefused(refusal(response.error as { code?: string }));
    } else {
      setProposal({ quest: response.data, titles: withTitle(titles, response.data.title), revision });
    }
  }

  async function start() {
    if (!current) {
      return;
    }
    const request = ++latest.current;
    setRefused(null);
    setRunning({ action: "start", revision });
    const response = await startQuest({ runId, baseRevision: revision, quest: current.quest });
    // After a success it stays locked: the reloaded run moves the revision.
    if (request === latest.current && response.error) {
      setRunning(null);
      setRefused(refusal(response.error as { code?: string }));
    }
  }

  function change(patch: Partial<MainQuest>) {
    setProposal((old) => old && { ...old, quest: { ...old.quest, ...patch } });
  }

  function cancel() {
    latest.current += 1;
    setProposal(null);
    setRunning(null);
    setRefused(null);
  }

  return {
    quest: current?.quest ?? null,
    pending,
    error: refused && !outdated ? refused.error : null,
    propose: () => void propose(),
    change,
    cancel,
    start: () => void start(),
  };
}
