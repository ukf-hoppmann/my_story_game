// How the app takes code from the website, used by the build and by the tests.
import { fileURLToPath } from "node:url";

/** The alias `@web/*`. */
export const WEB_SOURCES = fileURLToPath(new URL("../Frontend-Web/src", import.meta.url));

/** These exist exactly once at run time, from apk/node_modules, in the
 *  versions of the website. */
export const SHARED_PACKAGES = [
  "react",
  "react-dom",
  "react-redux",
  "@reduxjs/toolkit",
  "i18next",
  "react-i18next",
  "react-router-dom",
];
