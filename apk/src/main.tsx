import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/cinzel/latin-500.css";
import "@fontsource/cinzel/latin-600.css";
import "@fontsource/crimson-pro/latin-400.css";
import "@fontsource/crimson-pro/latin-400-italic.css";
import "@fontsource/crimson-pro/latin-500.css";
import "@fontsource/manrope/latin-400.css";
import "@fontsource/manrope/latin-500.css";
import "@fontsource/manrope/latin-600.css";
import "@fontsource/manrope/latin-700.css";
import "@web/styles/tokens.css";
import "./i18n";
import { App } from "./app/App";
import { createApp } from "./app/createApp";
import { appLinks } from "./native/appLinks";
import { appState } from "./native/appState";
import { loginWindow } from "./native/loginWindow";
import { sessionVault } from "./native/sessionVault";

const { controller, store } = createApp({ vault: sessionVault, loginWindow, appLinks, appState, now: () => Date.now() });
void controller.start();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App controller={controller} store={store} />
  </StrictMode>,
);
