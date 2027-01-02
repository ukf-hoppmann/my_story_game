// The app's routes. app/Navigation puts the screens on them.

export type GamePage = "story" | "world" | "goals" | "chronicle" | "style";

export const paths = {
  library: "/",
  newStory: "/new",
  game: (runId: string, page: GamePage = "story") =>
    `/stories/${encodeURIComponent(runId)}${page === "story" ? "" : `/${page}`}`,
};

/** Where "back" leads from a path; null from the first page. The pages of a
 *  game stand side by side, so each of them leads to the library; anything
 *  deeper leads one step up. */
export function parentPath(path: string): string | null {
  const parts = path.split("/").filter(Boolean);
  if (parts.length === 0) return null;
  if (parts[0] === "stories" && parts.length <= 3) return paths.library;
  return `/${parts.slice(0, -1).join("/")}`;
}
