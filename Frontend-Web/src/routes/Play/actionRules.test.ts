import { describe, expect, it } from "vitest";
import { allowedActions } from "./actionRules";

const idle = { input: "", turnRunning: false, isReplaying: false, isSubmitting: false, replayText: undefined };

describe("allowedActions", () => {
  it("offers „Weiter“ for an empty field and submitting for a text", () => {
    expect(allowedActions(idle)).toMatchObject({ canSubmit: false, canContinue: true, inputEmpty: true });
    expect(allowedActions({ ...idle, input: "  " })).toMatchObject({ canSubmit: false, canContinue: true });
    expect(allowedActions({ ...idle, input: "Los." })).toMatchObject({ canSubmit: true, canContinue: false });
  });

  it("allows nothing while a turn runs or a retelling is sent", () => {
    for (const busy of [{ turnRunning: true }, { isReplaying: true }]) {
      expect(allowedActions({ ...idle, input: "Los.", ...busy })).toMatchObject({ canSubmit: false, canContinue: false });
    }
  });

  it("holds „Weiter“ back while submitting or retelling", () => {
    expect(allowedActions({ ...idle, isSubmitting: true }).canContinue).toBe(false);
    expect(allowedActions({ ...idle, replayText: "Alt." })).toMatchObject({ canSubmit: false, canContinue: false });
  });

  it("retells a turn without input with an empty field", () => {
    expect(allowedActions({ ...idle, replayText: null })).toMatchObject({ canSubmit: true, canContinue: false });
  });
});
