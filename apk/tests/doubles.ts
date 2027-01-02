// Test doubles for the device functions and the backend calls of the session.
import type { Device } from "../src/app/createApp";
import { createSessionController, type SessionDependencies } from "../src/app/sessionController";
import { createPendingLogin } from "../src/app/pendingLogin";
import type { StoredSession } from "../src/native/sessionVault";

export const BACK = "io.github.ukf-hoppmann.storygame://login";

/** `protect` true stands for a device that guards the session with its screen lock. */
export function createDoubles(options: { stored?: string | null; protect?: boolean; launchUrl?: string } = {}) {
  let stored = options.stored ?? null;
  let time = 0;
  const activeListeners: ((active: boolean) => void)[] = [];
  let backListener: () => void = () => {};
  let urlListener: (url: string) => void = () => {};
  let closedListener: () => void = () => {};
  const dependencies = {
    vault: {
      save: vi.fn(async (token: string) => {
        stored = token;
      }),
      needsUnlock: vi.fn(async () => Boolean(options.protect) && stored !== null),
      load: vi.fn(async (): Promise<StoredSession> => (stored === null ? { status: "none" } : { status: "ready", token: stored })),
      clear: vi.fn(async () => {
        stored = null;
      }),
    },
    loginWindow: {
      open: vi.fn(async (_url: string) => {}),
      close: vi.fn(async () => {}),
      onClosed: (listener: () => void) => {
        closedListener = listener;
      },
    },
    appLinks: {
      launchUrl: vi.fn(async () => options.launchUrl),
      onOpen: (listener: (url: string) => void) => {
        urlListener = listener;
      },
    },
    appState: {
      onChange: (listener: (active: boolean) => void) => {
        activeListeners.push(listener);
      },
    },
    backButton: {
      onPress: (listener: () => void) => {
        backListener = listener;
        return () => {};
      },
      leave: vi.fn(),
    },
    now: () => time,
    pending: createPendingLogin(() => Date.now()),
    createVerifier: () => "the-verifier",
    challengeOf: async (verifier: string) => `challenge-of-${verifier}`,
    backendUrl: () => "https://backend.example.com",
    redeem: vi.fn(async (_code: string, _verifier: string) => ({ session_token: "new-token" })),
    endSession: vi.fn(async () => ({ logout_url: "https://provider.example.com/logout" })),
    clearData: vi.fn(),
  } satisfies SessionDependencies & Device;

  return {
    dependencies,
    controller: createSessionController(dependencies),
    stored: () => stored,
    pressBack: () => backListener(),
    openUrl: (url: string) => urlListener(url),
    closeWindow: () => closedListener(),
    /** The app goes to the background for that long and comes back. */
    away: (ms: number) => {
      activeListeners.forEach((listener) => listener(false));
      time += ms;
      activeListeners.forEach((listener) => listener(true));
    },
  };
}
