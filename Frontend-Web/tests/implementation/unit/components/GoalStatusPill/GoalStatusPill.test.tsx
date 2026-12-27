import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { GoalStatusPill } from "../../../../../src/components/GoalStatusPill/GoalStatusPill";

describe("GoalStatusPill", () => {
  it.each([
    ["open", "Offen"],
    ["completed", "Erledigt"],
    ["failed", "Gescheitert"],
    ["abandoned", "Aufgegeben"],
  ] as const)("names the status %s", (status, label) => {
    render(<GoalStatusPill status={status} />);

    expect(screen.getByText(label)).toHaveClass("status-pill", `status-pill--${status}`);
  });
});
