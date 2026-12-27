import { describe, expect, it } from "vitest";
import type { Goal, GoalStatus } from "../../../../../../src/api/types";
import { justEndedQuest, startLock, withTitle } from "../../../../../../src/routes/Play/newQuest/questModel";

function goal(status: GoalStatus, ended_at: number | null, patch: Partial<Goal> = {}): Goal {
  return { id: `${status}-${ended_at}`, kind: "main", title: "Quest", status, ended_at, ...patch } as Goal;
}

describe("justEndedQuest", () => {
  it.each(["completed", "failed"] as const)("is the main quest %s in the latest turn", (status) => {
    const ended = goal(status, 4);

    expect(justEndedQuest([goal("completed", 2), ended], 4)).toBe(ended);
  });

  it("takes the one stored last when two ended in this turn", () => {
    const later = goal("failed", 4);

    expect(justEndedQuest([goal("completed", 4), later], 4)).toBe(later);
  });

  it.each([
    ["given up", [goal("abandoned", 4)]],
    ["ended earlier", [goal("completed", 3)]],
    ["a side goal", [goal("completed", 4, { kind: "side" })]],
    ["followed by an open one", [goal("completed", 4), goal("open", null)]],
  ])("is none when %s", (_case, goals) => {
    expect(justEndedQuest(goals, 4)).toBeUndefined();
  });
});

describe("startLock", () => {
  it.each([
    [false, false, undefined],
    [true, false, "play.newQuest.locked.turnRunning"],
    [false, true, "play.newQuest.locked.trackingOff"],
    [true, true, "play.newQuest.locked.turnRunning"],
  ])("turn running %s, tracking off %s: %s", (turnRunning, trackingOff, key) => {
    expect(startLock({ turnRunning, trackingOff })).toBe(key);
  });
});

describe("withTitle", () => {
  it("keeps the latest ten titles", () => {
    const titles = Array.from({ length: 10 }, (_, index) => `T${index}`);

    expect(withTitle(titles, "neu")).toEqual([...titles.slice(1), "neu"]);
    expect(withTitle([], "a")).toEqual(["a"]);
  });
});
