// Composition root: wires the session to the device, the backend and the store.
import { API_BASE_URL, configureApi, endSession, redeemAppLogin } from "@web/api/client";
import type { AppLinks } from "../native/appLinks";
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
  // Before the first request: the app has no cookie, it sends its token.
  configureApi({ sessionToken: controller.token });
  return { controller, store };
}
