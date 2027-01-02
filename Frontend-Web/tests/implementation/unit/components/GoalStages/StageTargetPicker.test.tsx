import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import "../../../../../src/i18n";
import { StageFields } from "../../../../../src/components/GoalStages/StageFields";
import { StageTargetPicker } from "../../../../../src/components/GoalStages/targetPicker";

afterEach(cleanup);

const STAGES = [{ text: "Spuren finden", target: 2 }];

describe("StageTargetPicker", () => {
  it("is a plain selection without a replacement", () => {
    render(<StageFields stages={STAGES} onChange={() => {}} />);

    expect(screen.getByRole("combobox", { name: "Anzahl für Etappe 1" })).toHaveValue("2");
  });

  it("shows the given picker instead and takes its choice", async () => {
    const onChange = vi.fn();
    render(
      <StageTargetPicker.Provider
        value={({ value, options, label, onSelect }) => (
          <button type="button" aria-label={label} onClick={() => onSelect(options.at(-1)!)}>
            {value}
          </button>
        )}
      >
        <StageFields stages={STAGES} onChange={onChange} />
      </StageTargetPicker.Provider>,
    );

    await userEvent.click(screen.getByRole("button", { name: "Anzahl für Etappe 1" }));

    expect(screen.queryByRole("combobox")).toBeNull();
    expect(onChange).toHaveBeenCalledWith([{ text: "Spuren finden", target: 5 }]);
  });
});
