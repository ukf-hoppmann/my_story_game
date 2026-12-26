import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Tabs } from "../../../../../src/components/Tabs/Tabs";

const TABS = ["a", "b", "c"].map((id) => ({ id, label: id }));

function view(activeId: string) {
  return (
    <Tabs tabs={TABS} activeId={activeId} onChange={() => {}}>
      Inhalt
    </Tabs>
  );
}

/** A bar 150 wide with three tabs of 100 each, scrolled by `scrollLeft`. */
function layout() {
  vi.spyOn(HTMLElement.prototype, "getBoundingClientRect").mockImplementation(function (this: HTMLElement) {
    if (this.getAttribute("role") === "tablist") {
      return { left: 0, right: 150 } as DOMRect;
    }
    const index = TABS.findIndex((tab) => this.id === `tab-${tab.id}`);
    const left = index * 100 - (this.parentElement?.scrollLeft ?? 0);
    return { left, right: left + 100 } as DOMRect;
  });
}

describe("Tabs", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("scrolls the bar so the chosen tab is fully visible", () => {
    const { rerender } = render(view("a"));
    const bar = screen.getByRole("tablist");
    Object.defineProperty(bar, "scrollLeft", { value: 0, writable: true });
    layout();

    rerender(view("c"));
    expect(bar.scrollLeft).toBe(150);

    rerender(view("b"));
    expect(bar.scrollLeft).toBe(100);
  });
});
