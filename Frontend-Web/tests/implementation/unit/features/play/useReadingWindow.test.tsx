import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useReadingWindow } from "../../../../../src/features/play/useReadingWindow";

function Feed({ resetKey }: { resetKey: string }) {
  const { feedRef, visibleTurn, onScroll } = useReadingWindow(resetKey);
  return (
    <div ref={feedRef} onScroll={onScroll} data-testid="feed" data-visible={visibleTurn ?? "end"}>
      <div data-turn="0" />
      <div data-turn="1" />
      <div data-turn="2" />
    </div>
  );
}

const visible = () => screen.getByTestId("feed").dataset.visible;
const scroll = () => fireEvent.scroll(screen.getByTestId("feed"));

/** A feed 100 px high with three turns of 300 px each, scrolled to `scrollTop`. */
function layOut(scrollTop: number) {
  const feed = screen.getByTestId("feed");
  Object.defineProperty(feed, "clientHeight", { configurable: true, value: 100 });
  Object.defineProperty(feed, "scrollHeight", { configurable: true, value: 900 });
  feed.scrollTop = scrollTop;
  vi.spyOn(feed, "getBoundingClientRect").mockReturnValue({ top: 0 } as DOMRect);
  feed.querySelectorAll<HTMLElement>("[data-turn]").forEach((turn, index) => {
    vi.spyOn(turn, "getBoundingClientRect").mockReturnValue({ top: index * 300 - scrollTop } as DOMRect);
  });
}

describe("useReadingWindow", () => {
  afterEach(() => vi.restoreAllMocks());

  it("lands on the end of the feed when the content changes", () => {
    const { rerender } = render(<Feed resetKey="a" />);
    layOut(0);
    rerender(<Feed resetKey="b" />);
    expect(screen.getByTestId("feed").scrollTop).toBe(900);
  });

  it("leaves the scroll position alone while the content stays", () => {
    const { rerender } = render(<Feed resetKey="a" />);
    layOut(120);
    rerender(<Feed resetKey="a" />);
    expect(screen.getByTestId("feed").scrollTop).toBe(120);
  });

  it("names the turn at the top, and none at the end", () => {
    render(<Feed resetKey="a" />);
    layOut(320);
    scroll();
    expect(visible()).toBe("1");

    layOut(800);
    scroll();
    expect(visible()).toBe("end");
  });

  it("forgets the visible turn when the content changes", () => {
    const { rerender } = render(<Feed resetKey="a" />);
    layOut(20);
    scroll();
    expect(visible()).toBe("0");
    rerender(<Feed resetKey="b" />);
    expect(visible()).toBe("end");
  });
});
