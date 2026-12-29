import { useState } from "react";
import { readStored, writeStored } from "./storedText";

/** One choice remembered in the browser under `key`. `read` turns the stored
 *  text (`null` without one) into the value; it is stored as `String(value)`.
 *  With a blocked storage the choice only lasts for this visit. */
export function useStoredChoice<T extends string | boolean>(
  key: string,
  read: (stored: string | null) => T,
): [T, (next: T) => void] {
  const [value, setValue] = useState<T>(() => read(readStored(key)));

  function choose(next: T) {
    setValue(next);
    writeStored(key, String(next));
  }

  return [value, choose];
}
