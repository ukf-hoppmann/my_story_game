import { createContext, type ComponentType } from "react";

export interface TargetPickerProps {
  value: number;
  /** The targets that can be chosen. */
  options: number[];
  /** The id the visible label „Anzahl“ points to. */
  id: string;
  /** The accessible name, which also says the stage. */
  label: string;
  onSelect: (value: number) => void;
}

/** How `StageFields` lets the target of a stage be chosen. Without a provider
 *  it is a plain `<select>`. */
export const StageTargetPicker = createContext<ComponentType<TargetPickerProps> | null>(null);
