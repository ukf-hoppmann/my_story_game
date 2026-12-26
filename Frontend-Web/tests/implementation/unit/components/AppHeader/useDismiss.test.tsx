import { fireEvent, render, screen } from "@testing-library/react";
import { useRef } from "react";
import { describe, expect, it, vi } from "vitest";
import { useDismiss } from "../../../../../src/components/AppHeader/useDismiss";

function Box({ open, onDismiss }: { open: boolean; onDismiss: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useDismiss(open, ref, onDismiss);
  return (
    <>
      <div ref={ref}>
        <button type="button">innen</button>
      </div>
      <p>außen</p>
    </>
  );
}

describe("useDismiss", () => {
  it("dismisses on Escape and on a press outside, not inside", () => {
    const onDismiss = vi.fn();
    render(<Box open onDismiss={onDismiss} />);

    fireEvent.mouseDown(screen.getByRole("button", { name: "innen" }));
    fireEvent.keyDown(document.body, { key: "Enter" });
    expect(onDismiss).not.toHaveBeenCalled();

    fireEvent.mouseDown(screen.getByText("außen"));
    fireEvent.keyDown(document.body, { key: "Escape" });
    expect(onDismiss).toHaveBeenCalledTimes(2);
  });

  it("listens to nothing while closed", () => {
    const onDismiss = vi.fn();
    render(<Box open={false} onDismiss={onDismiss} />);

    fireEvent.mouseDown(screen.getByText("außen"));
    fireEvent.keyDown(document.body, { key: "Escape" });
    expect(onDismiss).not.toHaveBeenCalled();
  });
});
