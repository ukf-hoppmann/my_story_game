import { useEffect } from "react";
import { writeStored } from "../utils/storedText";
import { textSizeChosen } from "./appSlice";
import { useAppDispatch, useAppSelector } from "./hooks";
import { TEXT_SIZE_KEY, TEXT_SIZE_PERCENT, type TextSize } from "../utils/textSize";

/** The chosen text size: puts it on the page's root, so every `rem` follows, and
 *  remembers a new choice. Use it once, in the part that is on every page. */
export function useTextSize(): [TextSize, (next: TextSize) => void] {
  const size = useAppSelector((state) => state.app.textSize);
  const dispatch = useAppDispatch();

  useEffect(() => {
    // Normal sets nothing, so the browser's own setting stays in charge.
    document.documentElement.style.fontSize = size === "normal" ? "" : `${TEXT_SIZE_PERCENT[size]}%`;
  }, [size]);

  function choose(next: TextSize) {
    dispatch(textSizeChosen(next));
    writeStored(TEXT_SIZE_KEY, next);
  }

  return [size, choose];
}
