import { configureStore } from "@reduxjs/toolkit";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Provider } from "react-redux";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { apiSlice } from "../../../../../src/api/apiSlice";
import * as client from "../../../../../src/api/client";
import type { SceneImage } from "../../../../../src/api/types";
import { ChatBackgroundControls, ChatBackgroundLayer } from "../../../../../src/routes/Play/ChatBackground";

const RUN_ID = "11111111-1111-1111-1111-111111111111";

function image(turn: number, overrides: Partial<SceneImage> = {}): SceneImage {
  return {
    image_id: `img-turn-${turn}`,
    run_id: RUN_ID,
    turn_sequence: turn,
    status: "ready",
    model: "z-image-turbo",
    prompt_style: "sentences",
    loras: [],
    refine: false,
    refine_model: null,
    refine_strength: 0.35,
    width: 1024,
    height: 1024,
    seed: 7,
    prompt: "A tavern.",
    compact_prompt: null,
    error_message: null,
    created_at: "2026-10-04T12:00:00Z",
    completed_at: "2026-10-04T12:00:05Z",
    ...overrides,
  };
}

function renderWithStore(ui: React.ReactElement) {
  const store = configureStore({
    reducer: { [apiSlice.reducerPath]: apiSlice.reducer },
    middleware: (getDefaultMiddleware) => getDefaultMiddleware().concat(apiSlice.middleware),
  });
  return render(<Provider store={store}>{ui}</Provider>);
}

function mockImages(images: SceneImage[]) {
  vi.spyOn(client, "fetchSceneImageCapabilities").mockResolvedValue({ enabled: true, turn_window: 3 });
  vi.spyOn(client, "listSceneImages").mockResolvedValue({ images });
  return vi.spyOn(client, "fetchSceneImageBlob").mockResolvedValue(new Blob(["png"]));
}

describe("ChatBackground", () => {
  beforeEach(() => {
    vi.stubGlobal("URL", Object.assign(URL, { createObjectURL: vi.fn(() => "blob:scene"), revokeObjectURL: vi.fn() }));
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  describe("controls", () => {
    function renderControls(props: { active?: boolean; opacity?: number } = {}) {
      const onActiveChange = vi.fn();
      const onOpacityChange = vi.fn();
      renderWithStore(
        <ChatBackgroundControls
          runId={RUN_ID}
          active={props.active ?? false}
          opacity={props.opacity ?? 100}
          onActiveChange={onActiveChange}
          onOpacityChange={onOpacityChange}
        />,
      );
      return { onActiveChange, onOpacityChange };
    }

    it("offers nothing while the run has no ready picture", async () => {
      mockImages([image(1, { status: "pending" })]);
      renderControls();
      await waitFor(() => expect(client.listSceneImages).toHaveBeenCalled());
      expect(screen.queryByRole("button", { name: /Hintergrund/ })).not.toBeInTheDocument();
    });

    it("switches the background on and shows no slider while it is off", async () => {
      mockImages([image(1)]);
      const { onActiveChange } = renderControls();

      const toggle = await screen.findByRole("button", { name: /Szenenbild als Hintergrund/ });
      expect(toggle).toHaveAttribute("aria-pressed", "false");
      expect(screen.queryByRole("slider")).not.toBeInTheDocument();

      await userEvent.click(toggle);
      expect(onActiveChange).toHaveBeenCalledWith(true);
    });

    it("switches an active background off again", async () => {
      mockImages([image(1)]);
      const { onActiveChange } = renderControls({ active: true });
      const toggle = await screen.findByRole("button", { name: /Szenenbild als Hintergrund/ });
      expect(toggle).toHaveAttribute("aria-pressed", "true");
      await userEvent.click(toggle);
      expect(onActiveChange).toHaveBeenCalledWith(false);
    });

    it("shows the opacity slider from gone (0) to the full chat (100) while active", async () => {
      mockImages([image(1)]);
      const { onOpacityChange } = renderControls({ active: true, opacity: 100 });

      const slider = await screen.findByRole("slider", { name: /Deckkraft/ });
      expect(slider).toHaveAttribute("min", "0");
      expect(slider).toHaveAttribute("max", "100");
      expect(slider).toHaveValue("100");

      fireEvent.change(slider, { target: { value: "35" } });
      expect(onOpacityChange).toHaveBeenCalledWith(35);
    });
  });

  describe("layer", () => {
    it("shows the newest picture when no turn is given", async () => {
      const blob = mockImages([image(1), image(3)]);
      renderWithStore(<ChatBackgroundLayer runId={RUN_ID} />);

      await waitFor(() => expect(blob).toHaveBeenCalledWith(RUN_ID, "img-turn-3"));
      expect(await screen.findByTestId("chat-background")).toHaveAttribute("src", "blob:scene");
    });

    it("shows the picture in effect at the scrolled-to turn", async () => {
      const blob = mockImages([image(1), image(3)]);
      renderWithStore(<ChatBackgroundLayer runId={RUN_ID} turn={2} />);

      await waitFor(() => expect(blob).toHaveBeenCalledWith(RUN_ID, "img-turn-1"));
      expect(blob).not.toHaveBeenCalledWith(RUN_ID, "img-turn-3");
    });

    it("renders nothing without a picture", async () => {
      mockImages([]);
      renderWithStore(<ChatBackgroundLayer runId={RUN_ID} />);
      await waitFor(() => expect(client.listSceneImages).toHaveBeenCalled());
      expect(screen.queryByTestId("chat-background")).not.toBeInTheDocument();
    });
  });
});
