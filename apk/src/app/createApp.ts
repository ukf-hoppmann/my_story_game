// Composition root: wires the session to the device, the backend and the store.
import { API_BASE_URL, configureApi, endSession, redeemAppLogin } from "@web/api/client";
import type { AppLinks } from "../native/appLinks";
import type { AppState } from "../native/appState";
import type { LoginWindow } from "../native/loginWindow";
import type { SessionVault } from "../native/sessionVault";
import { createPendingLogin } from "./pendingLogin";
import { createSessionController, type SessionController } from "./sessionController";
import { clearUserData, createAppStore, type AppStore } from "./store";
import { challengeOf, createVerifier } from "./verifier";

export interface Device {
  vault: SessionVault;
  loginWindow: LoginWindow;
  appLinks: AppLinks;
  appState: AppState;
  /** Milliseconds, for measuring the time in the background. */
  now: () => number;
}

export function createApp(device: Device): { controller: SessionController; store: AppStore } {
  const store = createAppStore(() => void controller.expire());
  const controller: SessionController = createSessionController({
    ...device,
    pending: createPendingLogin(() => Date.now()),
    createVerifier,
    challengeOf,
    backendUrl: () => API_BASE_URL,
    redeem: redeemAppLogin,
    endSession,
    clearData: () => clearUserData(store),
  });
  // Before the first request: the app has no cookie, it sends its token, and
  // nothing at all while it is locked.
  configureApi({ sessionToken: controller.requestToken });
  return { controller, store };
}
