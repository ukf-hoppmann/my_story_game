import { useEffect } from "react";

/** The keys of the full-size picture, wherever the focus is: Escape closes,
 *  `+` (or `=`) and `-` zoom, `0` resets the zoom. */
export function useLightboxKeys({
  onClose,
  zoomIn,
  zoomOut,
  reset,
}: {
  onClose: () => void;
  zoomIn: () => void;
  zoomOut: () => void;
  reset: () => void;
}) {
  useEffect(() => {
    function handleKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        onClose();
      } else if (event.key === "+" || event.key === "=") {
        zoomIn();
      } else if (event.key === "-") {
        zoomOut();
      } else if (event.key === "0") {
        reset();
      }
    }
    document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [onClose, zoomIn, zoomOut, reset]);
}
