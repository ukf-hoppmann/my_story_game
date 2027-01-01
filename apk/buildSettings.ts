/** Stops a build that would not know its backend. */
export function checkBackendUrl(url: string | undefined): void {
  if (!url || !/^https:\/\/[^\s/?#]+(\/[^\s?#]*[^\s/?#])?$/.test(url)) {
    throw new Error(
      "VITE_API_BASE_URL is missing or not usable. Build with " +
        "VITE_API_BASE_URL=https://<backend domain> npm run build (https, no trailing slash).",
    );
  }
}
