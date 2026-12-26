// Architecture test for rule 1 of docs/development/architecture/frontend.md:
// imports point in one direction, and no screen imports from another screen.
import ts from "typescript";

const sources = import.meta.glob<string>("../../../src/**/*.{ts,tsx}", { query: "?raw", import: "default", eager: true });

// A folder may import from its own level and from any level with a higher number.
const FOLDER_LEVELS: Record<string, number> = {
  routes: 0,
  app: 1,
  features: 2,
  components: 3,
  api: 4,
  icons: 4,
  utils: 4,
  i18n: 4,
  // Only style sheets (design tokens); they import no code.
  styles: 4,
};

// Files directly under src belong to no folder, so each one is named here.
// The entry points put the application together and may import everything.
const ENTRY_POINTS = ["main.tsx", "App.tsx"];
// The build's version number; it imports nothing, so every folder may read it.
const LEAVES = ["appVersion.ts"];
// Ambient type declarations of the build tool.
const DECLARATIONS = ["vite-env.d.ts"];

// The route table puts the screens together, so it alone imports more than one.
const ROUTE_TABLE = "routes/routes.tsx";

const ROOT = "file:///project/src/";

/** The screen a path belongs to: a folder below routes. */
function screenOf(path: string): string | undefined {
  const [folder, screen, ...rest] = path.split("/");
  return folder === "routes" && rest.length > 0 ? screen : undefined;
}

function violationOf(from: string, to: string): string | undefined {
  if (LEAVES.includes(from)) return "a leaf file imports nothing";
  if (ENTRY_POINTS.includes(from) || LEAVES.includes(to)) return undefined;
  const fromLevel = FOLDER_LEVELS[from.split("/")[0]];
  const toLevel = FOLDER_LEVELS[to.split("/")[0]];
  if (fromLevel === undefined || toLevel === undefined) return "file or folder without a level";
  if (toLevel < fromLevel) return "against the import direction";
  const target = screenOf(to);
  if (target !== undefined && from !== ROUTE_TABLE && screenOf(from) !== target) {
    return "imports from another screen";
  }
  return undefined;
}

/** The file an import without an extension means; other imports (style sheets, data) stay as written. */
function fileOf(path: string): string {
  const candidates = [`${path}.ts`, `${path}.tsx`, `${path}/index.ts`, `${path}/index.tsx`];
  return candidates.find((candidate) => `../../../src/${candidate}` in sources) ?? path;
}

/** Relative imports of one file, as paths below src. Packages are not checked. */
function localImports(path: string, source: string): string[] {
  return ts
    .preProcessFile(source, true, true)
    .importedFiles.map((imported) => imported.fileName)
    .filter((specifier) => specifier.startsWith("."))
    .map((specifier) => new URL(specifier, new URL(path, ROOT)).href)
    // A file outside src is in no folder of the rule.
    .filter((url) => url.startsWith(ROOT))
    .map((url) => fileOf(url.slice(ROOT.length)));
}

const productionFiles = Object.entries(sources)
  .map(([key, source]) => [key.replace("../../../src/", ""), source] as const)
  .filter(([path]) => !/\.test\.tsx?$/.test(path) && path !== "setupTests.ts" && !DECLARATIONS.includes(path));

test("imports point in one direction and no screen imports from another", () => {
  // Guards against a pattern that silently matches nothing.
  expect(productionFiles.length).toBeGreaterThan(50);

  const violations = productionFiles.flatMap(([from, source]) =>
    localImports(from, source).flatMap((to) => {
      const reason = violationOf(from, to);
      return reason ? [`${from} -> ${to}: ${reason}`] : [];
    }),
  );

  expect(violations).toEqual([]);
});
