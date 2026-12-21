/** Frontend version: written into the bundle from `package.json` when the dev
 *  server or the build starts (see `define` in `vite.config.ts`), never read
 *  at run time. */
declare const __APP_VERSION__: string | undefined;

export const APP_VERSION: string =
  typeof __APP_VERSION__ === "string" ? __APP_VERSION__ : "unbekannt";
