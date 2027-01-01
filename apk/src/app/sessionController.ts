// Signing in and out of the app. Nothing here writes to a log or reports an
// error: the token must not reach either.
import type { AppLinks } from "../native/appLinks";
import type { LoginWindow } from "../native/loginWindow";
import type { SessionVault } from "../native/sessionVault";
import { parseLoginReturn, type LoginReturn } from "./loginReturn";
import type { PendingLogin } from "./pendingLogin";

export type SessionState =
  /** Reading the stored session or exchanging a code. */
  | { status: "starting" }
  | { status: "signedOut"; notice?: "loginFailed" | "expired" }
  /** The browser window is open. */
  | { status: "signingIn" }
  | { status: "signedIn" }
  | { status: "signingOut" };

export interface SessionDependencies {
  vault: SessionVault;
  loginWindow: LoginWindow;
  appLinks: AppLinks;
  pending: PendingLogin;
  createVerifier: () => string;
  challengeOf: (verifier: string) => Promise<string>;
  backendUrl: () => string;
  redeem: (code: string, verifier: string) => Promise<{ session_token: string }>;
  endSession: () => Promise<unknown>;
  /** Forgets what was loaded or typed for the user. */
  clearData: () => void;
}

export interface SessionController {
  state(): SessionState;
  subscribe(listener: () => void): () => void;
  /** For the requests to the backend; null while signed out. */
  token(): string | null;
  start(): Promise<void>;
  signIn(): Promise<void>;
  signOut(): Promise<void>;
  /** The backend refused the session. */
  expire(): Promise<void>;
}

const LOGOUT_WAIT_MS = 10_000;

/** Only what can stand in a header: anything else would show up in the error
 *  the browser raises for it. */
const USABLE_TOKEN = /^[\x21-\x7e]+$/;

export function createSessionController(dependencies: SessionDependencies): SessionController {
  const { vault, loginWindow, appLinks, pending } = dependencies;
  let state: SessionState = { status: "starting" };
  let token: string | null = null;
  const listeners = new Set<() => void>();
  // The same address can arrive twice: as launch address and as event.
  const handled = new Set<string>();

  function show(next: SessionState): void {
    state = next;
    listeners.forEach((listener) => listener());
  }

  async function forget(): Promise<void> {
    token = null;
    pending.clear();
    dependencies.clearData();
    await vault.clear().catch(() => {});
  }

  async function finishLogin(url: string, result: LoginReturn, verifier: string): Promise<void> {
    handled.add(url);
    const failed = (): SessionState =>
      token ? { status: "signedIn" } : { status: "signedOut", notice: "loginFailed" };
    let next: SessionState;
    if (result.kind === "error") {
      pending.clear();
      next = failed();
    } else {
      show({ status: "starting" });
      try {
        const { session_token } = await dependencies.redeem(result.code, verifier);
        if (!USABLE_TOKEN.test(session_token)) throw new Error("unusable session");
        await vault.save(session_token);
        dependencies.clearData();
        token = session_token;
        next = { status: "signedIn" };
      } catch {
        next = failed();
      }
      pending.clear();
    }
    await loginWindow.close();
    show(next);
  }

  /** Ignores everything but the way back of the running login. */
  async function receive(url: string): Promise<void> {
    const result = parseLoginReturn(url);
    const verifier = pending.verifier();
    if (!result || !verifier || handled.has(url)) return;
    await finishLogin(url, result, verifier);
  }

  return {
    state: () => state,
    token: () => token,
    subscribe(listener) {
      listeners.add(listener);
      return () => void listeners.delete(listener);
    },

    async start() {
      appLinks.onOpen((url) => void receive(url));
      loginWindow.onClosed(() => {
        // The verifier stays: Android may report the window closed just before
        // it delivers the way back.
        if (state.status === "signingIn") show(token ? { status: "signedIn" } : { status: "signedOut" });
      });
      const stored = await vault.load().catch(() => null);
      if (stored && !token && USABLE_TOKEN.test(stored)) token = stored;
      const launchUrl = await appLinks.launchUrl().catch(() => undefined);
      if (launchUrl) await receive(launchUrl);
      // An exchange that began meanwhile decides for itself.
      if (state.status === "starting" && handled.size === 0) {
        show(token ? { status: "signedIn" } : { status: "signedOut" });
      }
    },

    async signIn() {
      const verifier = dependencies.createVerifier();
      pending.start(verifier);
      show({ status: "signingIn" });
      try {
        const challenge = await dependencies.challengeOf(verifier);
        await loginWindow.open(`${dependencies.backendUrl()}/api/v1/auth/login?app_challenge=${challenge}`);
      } catch {
        pending.clear();
        show({ status: "signedOut", notice: "loginFailed" });
      }
    },

    async signOut() {
      if (state.status !== "signedIn") return;
      show({ status: "signingOut" });
      // The token goes in any case, also without an answer.
      let timer: ReturnType<typeof setTimeout> | undefined;
      await Promise.race([
        dependencies.endSession().catch(() => {}),
        new Promise((resolve) => (timer = setTimeout(resolve, LOGOUT_WAIT_MS))),
      ]);
      clearTimeout(timer);
      await forget();
      show({ status: "signedOut" });
    },

    async expire() {
      if (state.status !== "signedIn") return;
      show({ status: "signedOut", notice: "expired" });
      await forget();
    },
  };
}
