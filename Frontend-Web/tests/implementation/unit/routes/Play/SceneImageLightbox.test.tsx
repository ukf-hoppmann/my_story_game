import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { SceneImage } from "../../../../../src/api/types";
import { SceneImageLightbox } from "../../../../../src/routes/Play/SceneImageLightbox";

const IMAGE: SceneImage = {
  image_id: "22222222-2222-2222-2222-222222222222",
  run_id: "11111111-1111-1111-1111-111111111111",
  turn_sequence: 2,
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
};

function renderLightbox(onClose = vi.fn()) {
  render(<SceneImageLightbox image={IMAGE} imageUrl="blob:scene" alt="Szene" onClose={onClose} />);
  return { onClose, stage: () => document.querySelector<HTMLElement>(".scene-lightbox__stage")! };
}

describe("SceneImageLightbox zoom", () => {
  it("starts fitted and zooms with the buttons and back with reset", async () => {
    const { stage } = renderLightbox();
    expect(stage().style.transform).toContain("scale(1)");
    expect(screen.getByRole("button", { name: /Verkleinern/ })).toBeDisabled();

    await userEvent.click(screen.getByRole("button", { name: /Vergrößern \(\+\)/ }));
    expect(stage().style.transform).toContain("scale(1.5)");
    expect(screen.getByRole("button", { name: /Zoom zurücksetzen/ })).toHaveTextContent("150 %");

    await userEvent.click(screen.getByRole("button", { name: /Zoom zurücksetzen/ }));
    expect(stage().style.transform).toContain("scale(1)");
  });

  it("zooms with the keys + - and 0 without closing", async () => {
    const { stage, onClose } = renderLightbox();
    await userEvent.keyboard("+");
    expect(stage().style.transform).toContain("scale(1.5)");
    await userEvent.keyboard("-");
    expect(stage().style.transform).toContain("scale(1)");
    await userEvent.keyboard("++0");
    expect(stage().style.transform).toContain("scale(1)");
    expect(onClose).not.toHaveBeenCalled();
  });

  it("zooms in with the mouse wheel and toggles on double click", () => {
    const { stage } = renderLightbox();
    const frame = document.querySelector<HTMLElement>(".scene-lightbox__frame")!;
    fireEvent.wheel(frame, { deltaY: -300 });
    expect(stage().style.transform).not.toContain("scale(1)");

    fireEvent.doubleClick(frame);
    expect(stage().style.transform).toContain("scale(1)");
    fireEvent.doubleClick(frame);
    expect(stage().style.transform).toContain("scale(2.5)");
  });

  it("still closes on Escape and on a click on the backdrop", async () => {
    const { onClose } = renderLightbox();
    await userEvent.keyboard("{Escape}");
    expect(onClose).toHaveBeenCalledTimes(1);
    await userEvent.click(document.querySelector(".scene-lightbox")!);
    expect(onClose).toHaveBeenCalledTimes(2);
  });
});
