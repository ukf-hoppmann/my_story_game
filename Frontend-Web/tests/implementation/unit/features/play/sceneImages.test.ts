import { describe, expect, it } from "vitest";
import type { SceneImage } from "../../../../../src/api/types";
import { isSceneImageDue, versionsForTurn, versionsInEffectAt } from "../../../../../src/features/play/sceneImages";

function image(id: string, turn: number, status: SceneImage["status"] = "ready"): SceneImage {
  return {
    image_id: id,
    run_id: "run",
    turn_sequence: turn,
    status,
    model: null,
    prompt_style: "sentences",
    loras: [],
    refine: false,
    refine_model: null,
    refine_strength: 0.35,
    width: 1,
    height: 1,
    seed: 1,
    prompt: null,
    compact_prompt: null,
    error_message: null,
    created_at: "2026-10-05T00:00:00Z",
    completed_at: null,
  };
}

// Newest first, as the API returns them.
const IMAGES = [image("d", 5), image("c", 3, "failed"), image("b", 3), image("a", 3), image("z", 0)];

describe("versionsForTurn", () => {
  it("returns only the ready versions of exactly that turn, newest first", () => {
    expect(versionsForTurn(IMAGES, 3).map((i) => i.image_id)).toEqual(["b", "a"]);
    expect(versionsForTurn(IMAGES, 4)).toEqual([]);
  });
});

describe("versionsInEffectAt", () => {
  it("picks the most recent turn at or before the given turn", () => {
    expect(versionsInEffectAt(IMAGES, 4).map((i) => i.image_id)).toEqual(["b", "a"]);
    expect(versionsInEffectAt(IMAGES, 2).map((i) => i.image_id)).toEqual(["z"]);
  });

  it("uses the newest turn without a turn", () => {
    expect(versionsInEffectAt(IMAGES).map((i) => i.image_id)).toEqual(["d"]);
  });

  it("is empty when nothing is in effect yet", () => {
    expect(versionsInEffectAt([image("a", 3)], 2)).toEqual([]);
  });
});

describe("isSceneImageDue", () => {
  it("counts from the opening while the run has no image", () => {
    expect(isSceneImageDue([], 4, 5)).toBe(false);
    expect(isSceneImageDue([], 5, 5)).toBe(true);
  });

  it("counts from the latest turn that has an image, wherever it is in the list", () => {
    const images = [image("b", 2), image("a", 6)];

    expect(isSceneImageDue(images, 10, 5)).toBe(false);
    expect(isSceneImageDue(images, 11, 5)).toBe(true);
  });

  it("stays due after a missed turn", () => {
    expect(isSceneImageDue([image("a", 3)], 12, 5)).toBe(true);
  });

  it("counts a failed or running image as an attempt", () => {
    expect(isSceneImageDue([image("a", 5, "failed")], 6, 5)).toBe(false);
    expect(isSceneImageDue([image("a", 5, "pending")], 6, 5)).toBe(false);
  });

  it("makes one image per turn when set to every turn", () => {
    expect(isSceneImageDue([image("a", 5)], 5, 1)).toBe(false);
    expect(isSceneImageDue([image("a", 5)], 6, 1)).toBe(true);
  });
});
