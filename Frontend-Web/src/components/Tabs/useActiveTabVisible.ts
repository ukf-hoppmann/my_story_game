import { useLayoutEffect, type RefObject } from "react";

/** Scrolls the tab bar sideways, and never the page, so the selected tab is
 *  fully visible. The browser's own scroll on focus leaves a tab that is cut
 *  off, and a click does not scroll at all. */
export function useActiveTabVisible(barRef: RefObject<HTMLElement | null>, activeId: string) {
  useLayoutEffect(() => {
    const bar = barRef.current;
    const tab = bar?.querySelector('[aria-selected="true"]');
    if (!bar || !tab) {
      return;
    }
    const view = bar.getBoundingClientRect();
    const box = tab.getBoundingClientRect();
    if (box.left < view.left) {
      bar.scrollLeft -= view.left - box.left;
    } else if (box.right > view.right) {
      bar.scrollLeft += box.right - view.right;
    }
  }, [barRef, activeId]);
}
