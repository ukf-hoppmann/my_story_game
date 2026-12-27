import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ToggleField } from "../../../../../src/components/ToggleField/ToggleField";

describe("ToggleField", () => {
  it("names the checkbox by its label and describes it by the hint", () => {
    render(<ToggleField label="Quests" hint="Eine Erklärung." checked onChange={vi.fn()} />);

    const box = screen.getByRole("checkbox", { name: "Quests" });
    expect(box).toBeChecked();
    expect(box).toHaveAccessibleDescription("Eine Erklärung.");
  });

  it("reports the new state on a click on the label", async () => {
    const onChange = vi.fn();
    render(<ToggleField label="Quests" hint="Eine Erklärung." checked={false} onChange={onChange} />);

    await userEvent.click(screen.getByText("Quests"));

    expect(onChange).toHaveBeenCalledWith(true);
  });

  it("cannot be switched while disabled", async () => {
    const onChange = vi.fn();
    render(<ToggleField label="Quests" hint="Eine Erklärung." checked={false} disabled onChange={onChange} />);

    await userEvent.click(screen.getByText("Quests"));

    expect(onChange).not.toHaveBeenCalled();
  });
});
