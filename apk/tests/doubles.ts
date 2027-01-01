// Test doubles for the device functions and the backend calls of the session.
import { createSessionController, type SessionDependencies } from "../src/app/sessionController";
import { createPendingLogin } from "../src/app/pendingLogin";

export const BACK = "io.github.ukf-hoppmann.storygame://login";

export function createDoubles(options: { stored?: string | null; launchUrl?: string } = {}) {
  let stored = options.stored ?? null;
  let urlListener: (url: string) => void = () => {};
  let closedListener: () => void = () => {};
  const dependencies = {
    vault: {
      save: vi.fn(async (token: string) => {
        stored = token;
      }),
      load: vi.fn(async () => stored),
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
    pending: createPendingLogin(() => Date.now()),
    createVerifier: () => "the-verifier",
    challengeOf: async (verifier: string) => `challenge-of-${verifier}`,
    backendUrl: () => "https://backend.example.com",
    redeem: vi.fn(async (_code: string, _verifier: string) => ({ session_token: "new-token" })),
    endSession: vi.fn(async () => ({ logout_url: "https://provider.example.com/logout" })),
    clearData: vi.fn(),
  } satisfies SessionDependencies;

  return {
    dependencies,
    controller: createSessionController(dependencies),
    stored: () => stored,
    openUrl: (url: string) => urlListener(url),
    closeWindow: () => closedListener(),
  };
}
