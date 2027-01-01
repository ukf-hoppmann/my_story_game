import { describe, expect, it } from "vitest";
import { allowedActions } from "../../../../../src/features/play/actionRules";

const idle = { input: "", turnRunning: false, isReplaying: false, replayText: undefined };

describe("allowedActions", () => {
  it("offers to let the story continue for an empty field and submitting for a text", () => {
    expect(allowedActions(idle)).toEqual({ canSubmit: true, offersContinue: true, inputEmpty: true });
    expect(allowedActions({ ...idle, input: "  " })).toMatchObject({ canSubmit: true, offersContinue: true });
    expect(allowedActions({ ...idle, input: "Los." })).toMatchObject({ canSubmit: true, offersContinue: false });
  });

  it("allows nothing while a turn runs or a retelling is sent", () => {
    for (const busy of [{ turnRunning: true }, { isReplaying: true }]) {
      expect(allowedActions({ ...idle, input: "Los.", ...busy }).canSubmit).toBe(false);
      expect(allowedActions({ ...idle, ...busy }).canSubmit).toBe(false);
    }
  });

  it("needs a text to retell a turn that had an input", () => {
    expect(allowedActions({ ...idle, replayText: "Alt." })).toMatchObject({ canSubmit: false, offersContinue: false });
    expect(allowedActions({ ...idle, input: "Neu.", replayText: "Alt." }).canSubmit).toBe(true);
  });

  it("retells a turn without input with an empty field", () => {
    expect(allowedActions({ ...idle, replayText: null })).toMatchObject({ canSubmit: true, offersContinue: false });
  });
});
