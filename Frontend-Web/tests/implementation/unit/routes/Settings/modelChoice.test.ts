import { describe, expect, it } from "vitest";
import type { AdminModelOverview, AdminModelTask } from "../../../../../src/api/types";
import { commonModel, sharedModels } from "../../../../../src/routes/Settings/modelChoice";

const TASKS: AdminModelTask[] = ["story", "extraction"];

function overview(refs: Record<string, string>): AdminModelOverview {
  return {
    settings: TASKS.map((task) => ({
      version_id: task,
      task,
      model_ref: refs[task],
      temperature: null,
      max_output_tokens: null,
      source: "toml_seed",
      created_at: "2026-10-05T10:00:00Z",
      created_by: null,
      is_active: true,
      is_modified: false,
    })),
    candidates: [
      ...TASKS.map((task) => ({ task, model_ref: `${task}.a`, provider_id: "p", model_id: "a" })),
      { task: "story", model_ref: "story.b", provider_id: "p", model_id: "b" },
    ],
  };
}

describe("sharedModels", () => {
  it("lists only the models every task offers", () => {
    expect(sharedModels(overview({ story: "story.a", extraction: "extraction.a" }))).toEqual([
      { provider_id: "p", model_id: "a" },
    ]);
  });
});

describe("commonModel", () => {
  it("is the model all tasks use", () => {
    expect(commonModel(overview({ story: "story.a", extraction: "extraction.a" }))).toEqual({
      provider_id: "p",
      model_id: "a",
    });
  });

  it("is null when the tasks differ", () => {
    expect(commonModel(overview({ story: "story.b", extraction: "extraction.a" }))).toBeNull();
  });
});
