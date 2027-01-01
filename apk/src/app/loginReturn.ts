const RETURN_ADDRESS = "io.github.ukf-hoppmann.storygame://login";

export type LoginReturn = { kind: "code"; code: string } | { kind: "error" };

/** What the backend's way back into the app says, or null for anything else.
 *  Read as text: older web views do not take apart URLs of their own schemes. */
export function parseLoginReturn(url: string): LoginReturn | null {
  if (!url.startsWith(`${RETURN_ADDRESS}?`)) return null;
  const query = new URLSearchParams(url.slice(RETURN_ADDRESS.length));
  if (query.has("error")) return { kind: "error" };
  const code = query.get("code");
  return code ? { kind: "code", code } : null;
}
