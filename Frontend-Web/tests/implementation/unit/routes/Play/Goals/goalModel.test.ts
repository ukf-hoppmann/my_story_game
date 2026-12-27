import { describe, expect, it } from "vitest";
import type { Goal } from "../../../../../../src/api/types";
import { endedGoals, goalActions, goalPeriod } from "../../../../../../src/routes/Play/Goals/goalModel";

function goal(patch: Partial<Goal> = {}): Goal {
  return {
    id: "g1",
    kind: "main",
    title: "Den Kurier finden",
    description: "Finde ihn.",
    status: "open",
    owner_entity_ids: [],
    started_at: null,
    ended_at: null,
    stages: [{ text: "Den Kurier finden", target: 1, entries: [] }],
    ...patch,
  };
}

const ended = (id: string, endedAt: number, startedAt: number | null = null) =>
  goal({ id, status: "completed", ended_at: endedAt, started_at: startedAt });

describe("endedGoals", () => {
  it("leaves out open goals and puts the one that ended last first", () => {
    const goals = [ended("a", 3), goal({ id: "open" }), ended("b", 12, 4), ended("c", 7)];

    expect(endedGoals(goals).map((entry) => entry.id)).toEqual(["b", "c", "a"]);
  });

  it("puts the later begun, then the later stored goal first when both ended in one turn", () => {
    const goals = [ended("opening", 5), ended("late", 5, 4), ended("same", 5, 4)];

    expect(endedGoals(goals).map((entry) => entry.id)).toEqual(["same", "late", "opening"]);
  });
});

describe("goalPeriod", () => {
  it.each([
    [goal(), { key: "play.goals.period.sinceOpening" }],
    [goal({ started_at: 3 }), { key: "play.goals.period.since", params: { turn: 3 } }],
    [ended("a", 12, 3), { key: "play.goals.period.span", params: { from: 3, to: 12 } }],
    [ended("a", 3, 3), { key: "play.goals.period.single", params: { turn: 3 } }],
    [ended("a", 12), { key: "play.goals.period.openingTo", params: { to: 12 } }],
  ])("names the turns of begin and end (%#)", (entry, expected) => {
    expect(goalPeriod(entry)).toEqual(expected);
  });
});

describe("goalActions", () => {
  const idle = { turnRunning: false, trackingOff: false, mainQuestOpen: false };

  it("offers to check and to give up an open goal", () => {
    expect(goalActions(goal(), { ...idle, mainQuestOpen: true })).toEqual({
      actions: [
        { action: "check", allowed: true },
        { action: "abandon", allowed: true },
      ],
    });
  });

  it("offers to reopen an ended goal", () => {
    expect(goalActions(ended("a", 3), idle)).toEqual({ actions: [{ action: "reopen", allowed: true }] });
  });

  it("locks every action while a turn runs and says so", () => {
    const running = { ...idle, turnRunning: true, trackingOff: true };

    expect(goalActions(goal(), running)).toEqual({
      actions: [
        { action: "check", allowed: false },
        { action: "abandon", allowed: false },
      ],
      hint: "play.goals.locked.turnRunning",
    });
    expect(goalActions(ended("a", 3), running)).toEqual({
      actions: [{ action: "reopen", allowed: false }],
      hint: "play.goals.locked.turnRunning",
    });
  });

  it("locks only the check while the world is not tracked", () => {
    expect(goalActions(goal(), { ...idle, trackingOff: true })).toEqual({
      actions: [
        { action: "check", allowed: false },
        { action: "abandon", allowed: true },
      ],
      hint: "play.goals.locked.trackingOff",
    });
    expect(goalActions(ended("a", 3), { ...idle, trackingOff: true }).actions[0].allowed).toBe(true);
  });

  it("does not reopen a main quest while another one is open", () => {
    expect(goalActions(ended("a", 3), { ...idle, mainQuestOpen: true })).toEqual({
      actions: [{ action: "reopen", allowed: false }],
      hint: "play.goals.locked.mainQuestOpen",
    });
  });
});
