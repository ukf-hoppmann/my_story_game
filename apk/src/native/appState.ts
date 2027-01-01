import { App } from "@capacitor/app";

/** Whether the app is on screen. The browser window of the login counts as
 *  leaving it; telling the two apart is the caller's task. */
export interface AppState {
  onChange(listener: (active: boolean) => void): void;
}

export const appState: AppState = {
  onChange: (listener) => void App.addListener("appStateChange", ({ isActive }) => listener(isActive)),
};
