import { useState } from "react";

/** One choice remembered in the browser under `key`. `read` turns the stored
 *  text (`null` without one) into the value; it is stored as `String(value)`.
 *  With a blocked storage the choice only lasts for this visit. */
export function useStoredChoice<T extends string | boolean>(
  key: string,
  read: (stored: string | null) => T,
): [T, (next: T) => void] {
  const [value, setValue] = useState<T>(() => {
    try {
      return read(localStorage.getItem(key));
    } catch {
      return read(null);
    }
  });

  function choose(next: T) {
    setValue(next);
    try {
      localStorage.setItem(key, String(next));
    } catch {
      // Storage may be blocked; the choice then only lasts for this visit.
    }
  }

  return [value, choose];
}
