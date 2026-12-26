import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { PlayNav } from "../../../../../src/routes/Play/PlayNav";

describe("PlayNav", () => {
  it("selects a tab by click, Enter, and Space and marks the active one", async () => {
    const onSelect = vi.fn();
    render(<PlayNav activeTab="world" onSelect={onSelect} showSettings showGoals />);

    expect(screen.getByRole("button", { name: "Welt" })).toHaveClass("play-nav-item--active");
    expect(screen.getByRole("button", { name: "Geschichte" })).not.toHaveClass("play-nav-item--active");

    await userEvent.click(screen.getByRole("button", { name: "Geschichte" }));
    screen.getByRole("button", { name: "Chronik" }).focus();
    await userEvent.keyboard("{Enter}");
    screen.getByRole("button", { name: "Story-Einstellungen" }).focus();
    await userEvent.keyboard(" ");

    expect(onSelect.mock.calls).toEqual([["story"], ["chronicle"], ["settings"]]);
  });

  it("leaves out the settings and keeps „Ziele“ without function", () => {
    render(<PlayNav activeTab="story" onSelect={vi.fn()} showSettings={false} showGoals />);
    expect(screen.queryByRole("button", { name: "Story-Einstellungen" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Ziele" })).not.toBeInTheDocument();
    expect(screen.getByText("Ziele")).toBeInTheDocument();
  });

  it("leaves out „Ziele“ for a game without quests", () => {
    render(<PlayNav activeTab="story" onSelect={vi.fn()} showSettings showGoals={false} />);

    expect(screen.queryByText("Ziele")).not.toBeInTheDocument();
  });
});
