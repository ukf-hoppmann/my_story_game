const DAY_MS = 86_400_000;

/** When a story was last changed, the way the library says it. */
export function playedAt(iso: string, now: Date): string {
  const date = new Date(iso);
  const time = date.toLocaleTimeString("de-DE", { hour: "2-digit", minute: "2-digit" });
  const startOf = (value: Date) => new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
  // Rounded: a day of a clock change is not 24 hours long.
  const days = Math.round((startOf(now) - startOf(date)) / DAY_MS);
  if (days === 0) return `heute, ${time}`;
  if (days === 1) return `gestern, ${time}`;
  return date.toLocaleDateString("de-DE", {
    day: "numeric",
    month: "long",
    ...(date.getFullYear() !== now.getFullYear() && { year: "numeric" }),
  });
}
