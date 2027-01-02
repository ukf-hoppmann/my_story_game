/** The offered text sizes, in percent of the browser's own size. */
export const TEXT_SIZE_PERCENT = { small: 87.5, normal: 100, large: 115, xlarge: 130 } as const;

export type TextSize = keyof typeof TEXT_SIZE_PERCENT;

export const TEXT_SIZES = Object.keys(TEXT_SIZE_PERCENT) as TextSize[];

export const TEXT_SIZE_KEY = "textSize";

export function readTextSize(stored: string | null): TextSize {
  return TEXT_SIZES.find((size) => size === stored) ?? "normal";
}
