// The web app manifest makes the frontend installable (phone home screen) and
// is what the Android app (folder apk/) builds on.
/// <reference types="node" />
import { readFileSync } from "node:fs";
import manifestSource from "../../../public/manifest.webmanifest?raw";
import indexHtml from "../../../index.html?raw";

const iconFiles = import.meta.glob<string>("../../../public/icons/*.png", { query: "?inline", import: "default", eager: true });

/** Width and height from the PNG header of a `data:` URL. */
function pngSize(dataUrl: string): string {
  const bytes = atob(dataUrl.slice(dataUrl.indexOf(",") + 1, dataUrl.indexOf(",") + 33));
  const number = (start: number) => [0, 1, 2, 3].reduce((sum, i) => sum * 256 + bytes.charCodeAt(start + i), 0);
  return `${number(16)}x${number(20)}`;
}

const icon = (src: string) => iconFiles[`../../../public${src}`];
const manifest = JSON.parse(manifestSource) as {
  name: string;
  short_name: string;
  start_url: string;
  display: string;
  background_color: string;
  theme_color: string;
  icons: { src: string; sizes: string; type: string; purpose?: string }[];
};
// Read from disk: Vitest replaces imported style sheets with an empty module.
const tokens = readFileSync("src/styles/tokens.css", "utf8");
const voidColor = /--void:\s*(#[0-9a-f]{6});/.exec(tokens)?.[1];

describe("web app manifest", () => {
  it("names the app and starts it in its own window", () => {
    expect(manifest).toMatchObject({ name: "Story Game", short_name: "Story Game", start_url: "/", display: "standalone" });
  });

  it("uses the background color of the design tokens", () => {
    expect(voidColor).toBeDefined();
    expect([manifest.background_color, manifest.theme_color]).toEqual([voidColor, voidColor]);
    expect(indexHtml).toContain(`<meta name="theme-color" content="${voidColor}" />`);
  });

  it("offers the icon sizes browsers ask for, including a maskable one", () => {
    const offered = manifest.icons.map((entry) => `${entry.sizes} ${entry.purpose ?? "any"}`);
    expect(offered).toEqual(["192x192 any", "512x512 any", "512x512 maskable"]);
  });

  it("names only icon files that exist with the stated size", () => {
    for (const entry of manifest.icons) {
      expect(icon(entry.src), entry.src).toBeDefined();
      expect(pngSize(icon(entry.src)), entry.src).toBe(entry.sizes);
    }
  });

  it("is linked from index.html, together with the iPhone icon", () => {
    expect(indexHtml).toContain('<link rel="manifest" href="/manifest.webmanifest" />');
    expect(indexHtml).toContain('<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png" />');
    expect(pngSize(icon("/icons/apple-touch-icon.png"))).toBe("180x180");
  });
});
