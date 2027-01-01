// Architecture test for the rules 1, 2 and (for plugins) 4 of
// docs/development/architecture/android-app.md.
import ts from "typescript";

const app = import.meta.glob<string>("../src/**/*.{ts,tsx}", { query: "?raw", import: "default", eager: true });
const website = import.meta.glob<string>("../../Frontend-Web/src/**/*.{ts,tsx,css}", { query: "?raw", import: "default", eager: true });

const SHARED_FOLDERS = ["api", "features", "components", "icons", "utils", "i18n", "styles"];
// A folder may import from its own level and from any level with a higher number.
const FOLDER_LEVELS: Record<string, number> = { app: 0, screens: 1, ui: 2, native: 3, i18n: 3 };
const ENTRY_POINTS = ["main.tsx"];

const ROOT = "file:///project/src/";

function importsOf(source: string): string[] {
  return ts
    .preProcessFile(source, true, true)
    .importedFiles.map((imported) => imported.fileName);
}

function screenOf(path: string): string | undefined {
  const [folder, screen, ...rest] = path.split("/");
  return folder === "screens" && rest.length > 0 ? screen : undefined;
}

function violationOf(from: string, specifier: string): string | undefined {
  if (specifier.startsWith("@web/")) {
    const folder = specifier.split("/")[1];
    return SHARED_FOLDERS.includes(folder) ? undefined : `the website's folder ${folder} is not shared`;
  }
  if (specifier.startsWith("@capacitor/")) {
    return from.startsWith("native/") ? undefined : "only native/ imports Capacitor plugins";
  }
  if (!specifier.startsWith(".")) return undefined;

  const url = new URL(specifier, new URL(from, ROOT)).href;
  if (!url.startsWith(ROOT)) return "leaves src; shared code comes through @web/";
  const to = url.slice(ROOT.length);
  if (ENTRY_POINTS.includes(from)) return undefined;

  const fromLevel = FOLDER_LEVELS[from.split("/")[0]];
  const toLevel = FOLDER_LEVELS[to.split("/")[0]];
  if (fromLevel === undefined || toLevel === undefined) return "file or folder without a level";
  if (toLevel < fromLevel) return "against the import direction";
  const target = screenOf(to);
  if (target !== undefined && from.startsWith("screens/") && screenOf(from) !== target) {
    return "imports from another screen";
  }
  return undefined;
}

const files = Object.entries(app)
  .map(([key, source]) => [key.replace("../src/", ""), source] as const)
  .filter(([path]) => !path.endsWith(".d.ts"));

test("the app imports only what the rules allow", () => {
  // Guards against a pattern that silently matches nothing.
  expect(files.length).toBeGreaterThan(10);

  const violations = files.flatMap(([from, source]) =>
    importsOf(source).flatMap((specifier) => {
      const reason = violationOf(from, specifier);
      return reason ? [`${from} -> ${specifier}: ${reason}`] : [];
    }),
  );

  expect(violations).toEqual([]);
});

test.each([
  ["app/App.tsx", "@web/routes/Landing/Landing"],
  ["app/App.tsx", "@web/app/store"],
  ["app/App.tsx", "@capacitor/app"],
  ["app/App.tsx", "../../../Frontend-Web/src/api/client"],
  ["ui/Screen.tsx", "../screens/Home/Home"],
  ["screens/Home/Home.tsx", "../Start/Start"],
])("%s must not import %s", (from, specifier) => {
  expect(violationOf(from, specifier)).toBeDefined();
});

test("the website imports nothing from the app", () => {
  expect(Object.keys(website).length).toBeGreaterThan(50);

  const violations = Object.entries(website).flatMap(([path, source]) =>
    importsOf(source)
      .filter((specifier) => /(^|\/)apk\//.test(specifier))
      .map((specifier) => `${path} -> ${specifier}`),
  );

  expect(violations).toEqual([]);
});
